from argparse import ArgumentParser, Namespace


"""
What do we aim with this cli.py?
although there is a powershell wrapper on top of this module, a good 
clean call like the following below should work
* (pwsh) acccli -repl           -> python -i -m accpy
* (pwsh) acccli -write [args]   -> python -m accpy --write [args]  | [FUTURE]
* (pwsh) acccli -plot [args]    -> python -m accpy --plot [args]   | [FUTURE]
* (pwsh) acccli -backup         -> python -m accpy backup          | [IMPL]
it should automatically parse [args] (fields_path, join_path, etc...)
"""

def backup():
    pass



def get_args(argv=None) -> Namespace:
    parser = ArgumentParser()
    parser.add_argument()
    parser.add_argument()
    return parser.parse_args(argv)



def main():
    pass