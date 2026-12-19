import sys

from game.app import main


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        from game.selftest import check_release
        check_release()
    else:
        main()
