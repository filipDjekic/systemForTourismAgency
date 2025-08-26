#!/usr/bin/python3
"""
Database initialisation script for the seminarski application.

Running this script creates the required database tables and an initial
admin user.  It can be invoked manually from the command line to
prepare a fresh environment:

    python3 init_db.py

The script uses the helper functions defined in ``utils.py``.
"""

import os
import sys

# Ensure the CGI directory is on the import path.  ``utils.py`` resides
# within the ``cgi-bin`` subfolder of this project.  Without adding
# this directory to ``sys.path`` Python cannot locate the module when
# running this script as a standalone program.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CGI_DIR = os.path.join(BASE_DIR, "cgi-bin")
if CGI_DIR not in sys.path:
    sys.path.insert(0, CGI_DIR)
import utils


def main():
    utils.init_db()
    print("Database initialised at {}".format(utils.DB_FILE))


if __name__ == "__main__":
    main()
