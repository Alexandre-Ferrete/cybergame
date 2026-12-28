cd ~
for i in 1 2 3; do qemu-img create -f qcow2 -b modelo.qcow2 -F qcow2 balcao$i.qcow2; done
