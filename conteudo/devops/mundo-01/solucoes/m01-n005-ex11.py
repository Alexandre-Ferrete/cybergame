def incident_level(disk_percent, service_state):
    if service_state != "active" or disk_percent >= 95:
        return "critico"
    if disk_percent >= 80:
        return "aviso"
    return "ok"
