"""Interactive preview. Run from the project root with python -m tests.test_vertex_sql."""
from getpass import getpass


def main():
    from app.core.constants import env

    username = input("MySQL username: ").strip()
    password = getpass("MySQL password: ")
    model = input("Gemini model ID used by your app: ").strip()
    question = 'Which five clients have the largest total project budgets?'
    try:
        generator = env.build_sql_generator(username=username, password=password, model=model)
        print("Visible tables:", sorted(env.SQL_TABLES))
        print(generator.generate(question))
    except Exception:
        raise SystemExit("Preview failed. Check MySQL and Gemini configuration.") from None


if __name__ == "__main__":
    main()
