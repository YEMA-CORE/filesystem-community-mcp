# FileSystem Community

A minimal local MCP server for listing files, finding filenames and previewing UTF-8 text inside **one folder you choose**. It does not edit, upload, browse, run commands for the agent, or open a network listener. The client you connect can still receive file contents; only share a folder you intend that client to read.

## Quick start

This preview was tested on macOS (Apple silicon) and Linux with Python 3.12 and MCP 1.29.0. Windows is not supported. Use a separate virtual environment: the installed MCP 2.x SDK is not compatible with this preview.

1. Create a virtual environment with `python3 -m venv .venv`.
2. Install the dependency with `.venv/bin/python -m pip install -r requirements.txt`.
3. In a local MCP client with stdio support, configure the command as the absolute path to `.venv/bin/python` and pass these arguments: the absolute path to `server.py`, `--root`, and the absolute path to the folder you chose. Start with the included `examples` folder, not your home directory.
4. Ask the client to list the folder and read `sample.txt`.

For clients that accept an MCP JSON configuration, this is the shape (replace the example paths):

```json
{
  "mcpServers": {
    "filesystem-community": {
      "command": "/absolute/path/to/filesystem-community/.venv/bin/python",
      "args": [
        "/absolute/path/to/filesystem-community/server.py",
        "--root",
        "/absolute/path/to/filesystem-community/examples"
      ]
    }
  }
}
```

This only supports a local MCP client that can launch a child process. It does not provide remote access from a browser chat.

## What stays out

Paths returned are relative. Hidden entries, symbolic links, and nested mounts on a different device are excluded. File reads are limited to 64 KiB, searches to 2,000 scanned entries and 12 directory levels; results are capped at 100. Search matches filenames, not contents. These limits may yield incomplete results. There is no credential store, persistent index, browser, remote transport, or write/execute API.

Choose a dedicated shared folder; this is not a sandbox for other tools your client may have. This is a standalone community preview, not the production FileSystem deployment.

## Verify

Run `python -m unittest discover -s tests -v` after installing dependencies. The tests use only synthetic files.

## License

[MIT](LICENSE). Copyright (c) 2026 Mariano Brusa.
