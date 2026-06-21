def append_log(msg, log=None):
    """Append msg to log and return it. If no log is given, start with an empty one."""
    if log is None:
        log = []
    log.append(msg)
    return log
