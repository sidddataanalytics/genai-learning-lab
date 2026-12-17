# Opening the project in a dev container

The README's setup builds the project's Python environment by hand, in your WSL 2 Ubuntu. A **dev container** is another way to get the same environment, ready-made, with one click in VS Code. You can use either. You don't need both.

The configuration is one file: `.devcontainer/devcontainer.json`.

---

## What a dev container is

| | |
|---|---|
| **Plain meaning** | A small Linux system, running in Docker, that has exactly the tools this project needs: Python 3.12 and the project's libraries. VS Code connects to it. The editor window looks the same, but the terminal, Python and the tests all run *inside* the container. |
| **AS400 analogy** | A pre-built logical partition (LPAR) set up for one application, with its own library list already in place. You sign on and everything the application needs is there. Your source files stay where they are: the container uses your project folder rather than copying it. |
| **Alteryx analogy** | A packaged workflow (`.yxzp`) that carries its macros and settings with it, so it runs the same on anyone's machine. |

A few words you'll meet:

| Word | Meaning |
|---|---|
| **Image** | The template the container is built from, downloaded once. Here it's Microsoft's Python 3.12 image: Debian Linux with Python and common tools. Like a saved system image you restore from. |
| **Container** | A running copy of the image. You can throw it away and build a fresh one from the image at any time. |
| **Post-create command** | A command that runs once, right after the container is built. Here it installs the libraries: `pip install -r requirements.txt && pip install -e .` |
| **Forwarded port** | Lets a program inside the container be reached from Windows. Port 8888 is forwarded so JupyterLab opens in your Windows browser. |

### What `devcontainer.json` sets up

| Setting | What it does |
|---|---|
| `image` | Python 3.12 on Debian 12 ("bookworm"), from `mcr.microsoft.com`. |
| `postCreateCommand` | Installs `requirements.txt`, then the `rag_lab` package in editable mode, the same as README steps 3 and 4. |
| `forwardPorts` | Port 8888, for JupyterLab. |
| `extensions` | **Python** (`ms-python.python`) and **Jupyter** (`ms-toolsai.jupyter`), installed in VS Code automatically. |
| `settings` | Points VS Code at the container's Python, and turns on **pytest** in the Testing panel. |

There is no separate pytest extension to install. Running tests with pytest is built into the Python extension, and the settings switch it on.

---

## Before you start (once)

You already have WSL 2, VS Code and Docker Desktop. Check two more things:

1. **Docker Desktop can see WSL.** In Docker Desktop: *Settings → Resources → WSL integration*. Switch on your Ubuntu distribution, then *Apply & restart*. To check, run this in your Ubuntu terminal. It should print a version number with no error:

   ```bash
   docker version
   ```

2. **Install the Dev Containers extension.** In VS Code, open Extensions (`Ctrl+Shift+X`), search for **Dev Containers** (publisher: Microsoft, id `ms-vscode-remote.remote-containers`), and install it.

Keep the project inside the Linux file system (for example `~/genai-learning-lab`), not under `/mnt/c/...`. Files on the Windows drive are much slower inside a container.

---

## Opening the project in the container

1. In your Ubuntu terminal, go to the project folder and open VS Code there:

   ```bash
   cd ~/genai-learning-lab
   ```

   ```bash
   code .
   ```

2. VS Code notices `.devcontainer/devcontainer.json` and shows a pop-up at the bottom right: *"Folder contains a Dev Container configuration file."* Click **Reopen in Container**.

   No pop-up? Press `F1` (or `Ctrl+Shift+P`), type **Dev Containers: Reopen in Container**, and press Enter.

3. Wait. **The first time takes a few minutes**: Docker downloads the image (a large download), then the post-create command installs the libraries. Click *Show Log* in the notification to watch. The next time you open the project, it starts in seconds.

4. When it's ready, the bottom-left corner of VS Code shows **Dev Container: genai-learning-lab**. Open a terminal (`` Ctrl+` ``). The prompt now belongs to the container, and the project is at `/workspaces/genai-learning-lab`.

5. Check that everything works:

   ```bash
   pytest
   ```

   You should get the same result the README describes: 13 passed and 1 skipped, and the rest fail with `NotImplementedError` until you write each module. You can also run the tests from the **Testing** panel (the flask icon in the left bar).

6. To use JupyterLab:

   ```bash
   jupyter lab --no-browser --port 8888
   ```

   The terminal prints a link like `http://127.0.0.1:8888/lab?token=...`. `Ctrl+click` it to open it in your Windows browser. Alternatively, open a notebook in `notebooks/` directly in VS Code: the Jupyter extension runs it with the container's Python.

**To go back** to working without the container: `F1` → **Dev Containers: Reopen Folder in WSL**.

**After changing `requirements.txt`**, for example when you uncomment `chromadb`, either run `pip install -r requirements.txt` in the container's terminal, or rebuild: `F1` → **Dev Containers: Rebuild Container**. A rebuild runs the post-create command again.

---

## How this differs from the README's venv setup

| | README setup (venv) | Dev container |
|---|---|---|
| **Where Python runs** | Your WSL 2 Ubuntu. | A container, inside Docker. |
| **Python version** | Whatever your Ubuntu has (3.10 on 22.04, 3.12 on 24.04). | Always 3.12, the same as the GitHub tests. |
| **Setting up** | You run `apt install`, `python3 -m venv`, `source .venv/bin/activate` and the two `pip install` commands. | One click. The post-create command installs the libraries. |
| **Every new terminal** | Run `source .venv/bin/activate` first. | Nothing to do: the container's Python is already in use. |
| **If it breaks** | Delete `.venv` and set it up again. | *Rebuild Container*. |
| **Needs Docker** | No. | Yes, and Docker Desktop must be running. |

What stays the same: your files. The container uses your project folder directly, so your code, `notebooks/`, `data/` and `.env` are the same files whether you're inside the container or not. Git works in either.

If you already made a `.venv` folder with the README steps, you can leave it. VS Code is set to use the container's Python (`/usr/local/bin/python`), not `.venv`. Don't run `source .venv/bin/activate` inside the container: that `.venv` was built for your Ubuntu's Python, not the container's.

Secrets work the same way: put keys in `.env`, never in `devcontainer.json`. That file is committed to Git.

---

## Common problems

| Problem | What to check |
|---|---|
| **"Reopen in Container" isn't offered** | Is the Dev Containers extension installed? Did you open the project folder itself (the one containing `.devcontainer/`), not its parent? |
| **"Docker is not running" or "Cannot connect to the Docker daemon"** | Start Docker Desktop and wait until it says it's running. Check *Settings → Resources → WSL integration* is on for your Ubuntu. Then `docker version` in Ubuntu should work. |
| **The first start seems stuck** | The image download is large. Click *Show Log* to see progress. A slow or filtered company network makes this much slower. |
| **The post-create command failed** (red notification, `pip` errors in the log) | Usually a network problem reaching `pypi.org`. On a company network, a proxy or security tool that inspects secure web traffic can cause `SSL: CERTIFICATE_VERIFY_FAILED`. Try on your home network. Then run **Dev Containers: Rebuild Container**. |
| **`Permission denied` when installing or saving files** | The container's user, `vscode`, needs to own your project files. On WSL, VS Code matches the container user to your Ubuntu user automatically. Check that the project belongs to you, not root (`ls -ld ~/genai-learning-lab`). If it belongs to root because it was cloned with `sudo`, fix it with `sudo chown -R $USER:$USER ~/genai-learning-lab`, then rebuild. |
| **`ModuleNotFoundError: No module named 'rag_lab'`** | The post-create command didn't finish. Run `pip install -e .` in the container's terminal, or rebuild. |
| **VS Code uses the wrong Python** | `F1` → **Python: Select Interpreter** → choose `/usr/local/bin/python`. |
| **Port 8888 is already in use** | Probably a JupyterLab running outside the container. Stop it, or let VS Code pick another port: the *Ports* panel shows which Windows port maps to 8888. |
| **Everything is very slow** | Is the project under `/mnt/c/...`? Move it into your Linux home folder (`~`). |

---

## What was and wasn't tested

This configuration was tested in a Linux cloud environment with Docker and Microsoft's `devcontainer` command-line tool, which reads the same `devcontainer.json` as VS Code. Two settings were changed for that test only, not in the file: the test environment's own security certificate was added so `pip` could reach `pypi.org`, and the project folder was given to an ordinary user instead of root, as it is on WSL.

**Tested and working:**

- The image downloads, and the container is created.
- The post-create command installs every library in `requirements.txt` and the `rag_lab` package.
- Inside the container: the user is `vscode`, Python is 3.12 at `/usr/local/bin/python`, `import rag_lab` uses the project folder, and `pytest` gives 13 passed and 1 skipped, with the rest the expected stub failures.
- `jupyter lab --no-browser --port 8888` starts and answers on port 8888 inside the container.

**Not tested** (no Windows, WSL or VS Code in the test environment):

- Docker Desktop on Windows with WSL integration.
- The VS Code steps: the **Reopen in Container** pop-up, the extensions being installed, the settings, and the Testing panel.
- Port forwarding to the Windows browser.
- First-start time on a home connection.

If any step here doesn't match what you see, the VS Code log (*Show Log*) is the place to start.
