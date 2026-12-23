def release_problems(release):
    problems = []
    if "version" not in release:
        problems.append("falta a versao")
    port = release.get("port")
    if not isinstance(port, int) or not 1 <= port <= 65535:
        problems.append("porta invalida")
    if release.get("tests_ok") is not True:
        problems.append("testes falhados")
    return problems
