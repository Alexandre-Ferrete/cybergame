def can_deploy(results):
    if not results:
        return False
    for state in results.values():
        if state != "success":
            return False
    return True
