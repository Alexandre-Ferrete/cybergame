def missing_keys(config):
    missing = []
    for key in ["nome", "porta", "replicas"]:
        if key not in config:
            missing.append(key)
    return missing
