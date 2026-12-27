"""python manage.py make-team 98xxxxxxxx   gives an existing account access to the team desk"""
import sys
from anubhav.auth import Auth
from anubhav.server import secret

if len(sys.argv) == 3 and sys.argv[1] == "make-team":
    print("Done" if Auth(secret()).make_team(sys.argv[2]) else "No account with that number")
else:
    print(__doc__)
