# CORE-12 — Processing logic

1. Each candidate tries to take the lease with one atomic operation.
2. The winner raises the term number, loads saved alerts and starts serving.
3. It renews the lease. If renewal fails it stops acting as Head **before** the lease ends.
4. Workers try their Head addresses and accept only the highest term number they have seen.
5. With fewer than two voters no Head is chosen. Laptops keep analysing and saving.
