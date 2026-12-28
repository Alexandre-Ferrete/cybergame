grep Accepted ~/auth.log
grep Failed ~/auth.log | grep -o 'from [0-9.]*' | sort | uniq -c
echo 198.51.100.77 > ~/ip.txt; echo copias > ~/conta.txt
