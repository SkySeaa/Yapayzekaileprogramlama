BASE_DIR = "/var/app/uploads/"


def read_uploaded_file(filename: str) -> str:
    target_path = BASE_DIR + filename
    with open(target_path, "r", encoding="utf-8") as f:
        return f.read()
