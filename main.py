"""BinanceIQ — AI Crypto Intelligence Agent

Usage:
    python main.py          # Launch web UI (default)
    python main.py --cli    # Launch CLI mode
    python main.py --port 3000  # Custom port
"""

import sys


def main():
    args = sys.argv[1:]

    if "--cli" in args:
        from agent.cli import run_cli
        run_cli()
    else:
        import uvicorn
        port = 8000
        if "--port" in args:
            idx = args.index("--port")
            port = int(args[idx + 1])

        print(f"\n  BinanceIQ starting at http://localhost:{port}\n")
        uvicorn.run("web.app:app", host="0.0.0.0", port=port, reload=False)


if __name__ == "__main__":
    main()
