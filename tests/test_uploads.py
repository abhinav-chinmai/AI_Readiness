import sqlite3
import tempfile
import unittest
from contextlib import closing
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock, patch

from fastapi import HTTPException, UploadFile

from app.api.v2 import uploads
from app.core import logging_config
from app.features.ingestion.models import ExtractionResult
from app.features.indexing.models import IndexingResult
from app.features.uploads.rag_workflow import RAGWorkflow


class UploadTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path = root / "catalog.sqlite3"
        self.enterContext(patch.multiple(uploads.env, DATABASE_PATH=self.path, UPLOAD_DIR=root))
        self.enterContext(patch.object(logging_config, "LOG_DIR", root))
        ingestion = Mock()
        self.process = ingestion.process
        self.indexing = Mock()
        self.indexing.process.side_effect = lambda extraction, logger: IndexingResult(
            extraction.document_id, 1, 1, 0, 0, "test", 3, 1, "test_collection"
        )
        workflow = RAGWorkflow(ingestion, self.indexing)
        self.enterContext(patch.object(uploads, "get_workflow", return_value=workflow))

    def query(self, sql):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute(sql).fetchall()

    def upload(self, name="example.pdf"):
        stream = BytesIO(b"source")
        try:
            return uploads.upload_document(UploadFile(stream, filename=name))
        finally:
            self.assertTrue(stream.closed)

    def extract(self, run_id, source, output_dir, logger):
        self.assertEqual(self.query("SELECT status, size_bytes FROM logs"), [("running", 6)])
        logger.warning("sample warning")
        outputs = {"markdown": source.with_suffix(".md"), "json": source.with_suffix(".json")}
        for path in outputs.values():
            path.write_bytes(b"{}")
        return ExtractionResult(run_id, source, source.parent, outputs)

    def test_success(self):
        self.process.side_effect = self.extract
        result = self.upload()
        run_id = result["document_id"]
        self.assertEqual(result["upload_id"], run_id)
        self.assertEqual(result["indexing"]["document_id"], run_id)
        self.assertEqual(result["indexing"]["vectors_stored"], 1)
        prefix = result["file_id"] + "_example"
        self.assertCountEqual(self.query("SELECT filename FROM files"),
                              [(prefix + ".md",), (prefix + ".json",)])
        self.assertEqual(self.query("SELECT log_id, content, size_bytes FROM files"),
                         [(run_id, b"{}", 2)] * 2)
        status, log = self.query("SELECT status, logs FROM logs")[0]
        self.assertEqual(status, "success")
        self.assertIn("sample warning", log)
        self.assertIn("Upload session ended", log)

    def test_index_failure_retains_artifacts(self):
        self.process.side_effect = self.extract
        self.indexing.process.side_effect = RuntimeError("Index failure")
        with self.assertRaises(HTTPException) as raised:
            self.upload()
        self.assertEqual(raised.exception.status_code, 500)
        self.assertEqual(self.query("SELECT status FROM logs"), [("fail",)])
        self.assertEqual(self.query("SELECT count(*) FROM files"), [(2,)])

    def test_rejected(self):
        with self.assertRaises(HTTPException) as raised:
            self.upload("bad.exe")
        self.assertEqual(raised.exception.status_code, 400)
        self.process.assert_not_called()
        self.assertEqual(self.query("SELECT status FROM logs"), [("fail",)])

    def test_failed_second_insert(self):
        def extract(*args):
            result = self.extract(*args)
            self.query("""CREATE TRIGGER reject_json BEFORE INSERT ON files
                        WHEN NEW.kind='json' BEGIN SELECT RAISE(ABORT,'test failure'); END""")
            return result

        self.process.side_effect = extract
        with self.assertRaises(HTTPException) as raised:
            self.upload()
        self.assertEqual(raised.exception.status_code, 500)
        self.indexing.process.assert_not_called()
        self.assertEqual(self.query("SELECT * FROM files"), [])
        status, log = self.query("SELECT status, logs FROM logs")[0]
        self.assertEqual(status, "fail")
        self.assertIn("test failure", log)
