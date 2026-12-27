ssh-keygen -q -t ed25519 -N '' -f ~/.ssh/id_ed25519
printf '#!/bin/bash\necho nabo-de-teste\n' > /tmp/p; chmod +x /tmp/p
SSH_ASKPASS=/tmp/p SSH_ASKPASS_REQUIRE=force ssh-copy-id -o StrictHostKeyChecking=accept-new ops@10.16.1.30
