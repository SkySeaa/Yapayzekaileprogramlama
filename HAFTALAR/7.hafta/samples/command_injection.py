import os


def ping_host(host: str):
    command = f"ping -c 1 {host}"
    return os.system(command)
