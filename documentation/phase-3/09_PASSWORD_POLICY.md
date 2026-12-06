# 09 Password Policy

New passwords require at least 12 characters and a 1024-character maximum. Argon2id parameters use time cost 3, memory cost 64 MiB, parallelism 2, 32-byte hash and 16-byte salt. Password hashing is rechecked for parameter rehashing after successful login.

No periodic change policy or plaintext/password logging is used.