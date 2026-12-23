def count_server_errors(lines):
    return sum(1 for line in lines if 500 <= int(line.split()[3]) <= 599)
