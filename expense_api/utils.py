from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()


def hash_password(password:str):
    return password_hash.hash(password)

def check_password(login_attempt, stored_password):
    return password_hash.verify(login_attempt, stored_password)