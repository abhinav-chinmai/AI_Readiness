from pathlib import Path
from collections.abc import Iterator


def discover_files(
    source: Path,
) -> Iterator[Path]:

    source = source.resolve(strict=True)

    if source.is_file():
        yield source

    elif source.is_dir():

        for path in sorted(source.rglob("*")):

            if path.is_file() and not path.is_symlink():
                yield path