def disk_status(percent):
    if percent >= 90:
        return "critico"
    if percent >= 80:
        return "aviso"
    return "ok"
