tcpdump -n -r ~/noite.pcap 2>/dev/null | grep 'Flags \[R' | cut -d' ' -f5 | cut -d. -f1-4 | sort | uniq -c | sort -nr | head -n 3
echo 10.0.5.137 > ~/origem.txt
