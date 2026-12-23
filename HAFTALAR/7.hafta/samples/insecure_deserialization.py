import pickle


def load_session_payload(raw_bytes: bytes):
    return pickle.loads(raw_bytes)
