import os
import sys

root = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(root, p) for p in ('shim', 'engine', 'engine/workers', 'vendor', 'packages')]
import certifi

os.environ.update(SSL_CERT_FILE=certifi.where(), SAVEGARAGE_INPROC='1', SAVEGARAGE_HTTP='python',
                  SAVEGARAGE_NETIFS='1', SAVEGARAGE_DT_ANNOUNCE='1', SAVEGARAGE_NO_BROWSER='1')
import app

app.UPDATER.start = lambda: None  # this build is updated by rebuilding it
app.main()
