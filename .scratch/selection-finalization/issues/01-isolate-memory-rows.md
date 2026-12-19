# Isolate stored rows from caller mutations

Status: complete

Both test_read_payload_is_detached_after_commit and test_saved_payload_is_detached_from_input initially observed revision b instead of a because the nested payload was shared. Each passed after copying at its respective repository operation
