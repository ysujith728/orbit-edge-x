# CORE-19 — Processing logic

1. `live setup` creates a private certificate authority on the Head laptop. Its key never leaves that laptop.
2. It creates one setup file for each laptop.
3. A worker connects only to a Head with a matching certificate.
4. The Head accepts only keys that are on its list.
5. Removing a laptop closes its session at the next message.
