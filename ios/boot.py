import os
import sys

root = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(root, p) for p in ('shim', 'engine', 'engine/workers', 'vendor', 'packages')]
import faulthandler
import threading
import time
import traceback

import certifi

# Everything the engine prints or crashes on goes to data/engine.log, readable in the Files app.
os.makedirs(os.environ['SAVEGARAGE_DATA'], exist_ok=True)
log = open(os.path.join(os.environ['SAVEGARAGE_DATA'], 'engine.log'), 'a', buffering=1, encoding='utf-8')
sys.stdout = sys.stderr = log
faulthandler.enable(log)


def note(*parts):
    log.write(' '.join([time.strftime('%H:%M:%S'), *map(str, parts)]) + '\n')



os.environ.update(SSL_CERT_FILE=certifi.where(), SAVEGARAGE_INPROC='1', SAVEGARAGE_HTTP='python',
                  SAVEGARAGE_NETIFS='1', SAVEGARAGE_DT_ANNOUNCE='1', SAVEGARAGE_NO_BROWSER='1')
import app

app.UPDATER.start = lambda: None  # this build is updated by rebuilding it


def traced(cls):
    post = cls.do_POST

    def do_POST(self):
        path = self.path.split('?')[0]
        note('start', path)
        try:
            post(self)
            note('end', path)
        except BaseException:
            note('failed', path, traceback.format_exc())
            raise

    cls.do_POST = do_POST


traced(app.H)
note('engine starting', sys.platform)
try:
    app.main()
finally:
    note('engine stopped', traceback.format_exc())
