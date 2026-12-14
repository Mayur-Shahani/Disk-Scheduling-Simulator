# Disk Scheduling Simulator

An interactive desktop application developed using **Python, PySide6, and Matplotlib** to demonstrate and visualize six disk scheduling algorithms used in Operating Systems.

This project helps students understand how disk scheduling algorithms process disk requests, move the disk head, and calculate total head movement through interactive visualizations and performance comparisons.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Features](#2-features)
3. [Algorithms Included](#3-algorithms-included)
4. [System Requirements](#4-system-requirements)
5. [Required Software](#5-required-software)
6. [VS Code Extensions](#6-vs-code-extensions)
7. [Download the Project](#7-download-the-project)
8. [Open the Project in VS Code](#8-open-the-project-in-vs-code)
9. [Create a Virtual Environment](#9-create-a-virtual-environment)
10. [Install Dependencies](#10-install-dependencies)
11. [Run the Application](#11-run-the-application)
12. [Run Tests](#12-run-tests)
13. [Project Structure](#13-project-structure)
14. [Understanding the Results](#14-understanding-the-results)
15. [Troubleshooting](#15-troubleshooting)
16. [Technologies Used](#16-technologies-used)
17. [Academic Information](#17-academic-information)

---

## 1. Project Overview

Disk Scheduling Simulator is an educational application that demonstrates how an operating system manages disk I/O requests using different disk scheduling algorithms.

Users can configure disk parameters, select a scheduling algorithm, and watch the disk head move between requested cylinders.

The application provides visual and numerical information to help users understand and compare algorithm performance.

## 2. Features

- Six disk scheduling algorithms.
- Interactive configuration of disk parameters.
- User-selectable initial disk head position.
- Direction selection for algorithms that require a sweep direction.
- Visual representation of disk head movement.
- Live simulation with playback controls.
- Play, pause, next, previous, and reset controls.
- Adjustable simulation speed.
- Real-time movement tracking.
- Progressive movement trace synchronized with the simulation.
- Total head movement and average movement calculations.
- Algorithm comparison.
- Input validation and error handling.
- Automated unit tests.

## 3. Algorithms Included

| Algorithm | Description |
|---|---|
| FCFS | Processes requests in their arrival order. |
| SSTF | Selects the request closest to the current head position. |
| SCAN | Moves towards a disk boundary before reversing direction. |
| C-SCAN | Moves in one direction and returns to the opposite boundary circularly. |
| LOOK | Reverses direction after servicing the last request in the current direction. |
| C-LOOK | Moves circularly between the last requests in each direction. |

## 4. System Requirements

Before installing the project, make sure your computer meets these requirements.

| Requirement | Recommended |
|---|---|
| Operating System | Windows 10 or Windows 11 |
| Python | Python 3.11 or 3.12 |
| RAM | 4 GB or more |
| Storage | At least 500 MB free |
| Internet | Required for initial downloads |
| Code Editor | Visual Studio Code |

Python 3.11 or 3.12 is recommended for a straightforward setup.

## 5. Required Software

Install the following software before proceeding.

### 5.1 Python

Python is the programming language used to develop this project.

**Download:** https://www.python.org/downloads/

Installation steps:

1. Open the Python download website.
2. Download Python 3.11 or 3.12 for Windows.
3. Run the downloaded installer.
4. On the first installation screen, enable **Add Python to PATH**.
5. Click **Install Now**.
6. Wait for the installation to finish.

Verify the installation by opening PowerShell or Command Prompt:

```powershell
py --version
```

You should see the installed Python version.

If the `py` command is unavailable, try:

```powershell
python --version
```

### 5.2 Visual Studio Code

Visual Studio Code is the recommended editor for opening and managing the project.

**Download:** https://code.visualstudio.com/

Installation steps:

1. Open the official website.
2. Download Visual Studio Code for Windows.
3. Run the installer.
4. Follow the installation instructions.
5. Launch Visual Studio Code.

### 5.3 Git (Optional)

Git is required only if you want to clone the project using a GitHub repository URL. It is not required if you download the ZIP file.

**Download:** https://git-scm.com/downloads

After installation, verify it:

```powershell
git --version
```

---

## 6. VS Code Extensions

The following two extensions are recommended for Python development.

### Extension 1: Python

**Publisher:** Microsoft  
**Extension ID:** `ms-python.python`

Purpose:
- Python interpreter selection.
- Running Python files.
- Python debugging.
- Virtual environment integration.

Installation:

1. Open Visual Studio Code.
2. Click the Extensions icon in the left sidebar.
3. Search for `Python`.
4. Select **Python** published by Microsoft.
5. Click **Install**.

Direct link: https://marketplace.visualstudio.com/items?itemName=ms-python.python

### Extension 2: Pylance

**Publisher:** Microsoft  
**Extension ID:** `ms-python.vscode-pylance`

Purpose:
- Python code suggestions.
- Intelligent code completion.
- Error detection.
- Code navigation and analysis.

Installation:

1. Open the Extensions panel in VS Code.
2. Search for `Pylance`.
3. Select **Pylance** published by Microsoft.
4. Click **Install**.

Direct link: https://marketplace.visualstudio.com/items?itemName=ms-python.vscode-pylance

**Important:** These extensions improve the development experience. They are not Python package dependencies, and the application can run without them.

---

## 7. Download the Project

There are two ways to download the project.

### Method A: Download ZIP (No Git Required)

1. Open the project's GitHub repository.
2. Click the green **Code** button.
3. Select **Download ZIP**.
4. Wait for the ZIP file to download.
5. Right-click the downloaded ZIP file.
6. Select **Extract All**.
7. Choose a suitable location for the extracted folder.

Open the extracted project folder in the next step.

### Method B: Clone Using Git

If Git is installed, open PowerShell and run:

```powershell
git clone YOUR_REPOSITORY_URL
```

Replace `YOUR_REPOSITORY_URL` with the actual HTTPS URL of this GitHub repository.

For example:

```powershell
git clone https://github.com/USERNAME/Disk-Scheduling-Simulator.git
```

Then enter the project folder:

```powershell
cd Disk-Scheduling-Simulator
```

---

## 8. Open the Project in VS Code

If you downloaded the ZIP file, first open PowerShell in the extracted project directory.

Alternatively:

1. Open Visual Studio Code.
2. Select **File → Open Folder**.
3. Navigate to the extracted `Disk-Scheduling-Simulator` folder.
4. Select the folder.
5. Click **Select Folder**.

Open the integrated terminal:

- Select **Terminal → New Terminal**.
- Or press `Ctrl + Shift + ``.

Make sure the terminal is opened in the main project directory, where `main.py` and `requirements.txt` are located.

You can verify your current directory by running:

```powershell
Get-Location
```

---

## 9. Create a Virtual Environment

A virtual environment keeps this project's Python dependencies separate from other Python projects on your computer.

In the VS Code terminal, run:

```powershell
py -m venv .venv
```

This creates a virtual environment named `.venv`.

### Activate the Virtual Environment

For Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

For Windows Command Prompt:

```cmd
.venv\Scripts\activate.bat
```

After successful activation, your terminal should show `(.venv)` at the beginning of the command line.

### If PowerShell Blocks Activation

If you receive an execution policy error, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then activate the environment again:

```powershell
.\.venv\Scripts\Activate.ps1
```

This changes the policy only for the current PowerShell process.

---

## 10. Install Dependencies

This project uses **2 direct Python dependencies** listed in `requirements.txt`.

| Dependency | Purpose |
|---|---|
| PySide6 | Creates the desktop graphical user interface. |
| Matplotlib | Creates disk head movement graphs and visualizations. |

Their versions are managed through the project's `requirements.txt` file.

### Install All Dependencies

First, make sure the virtual environment is activated.

Upgrade pip:

```powershell
py -m pip install --upgrade pip
```

Install the project dependencies:

```powershell
py -m pip install -r requirements.txt
```

This command automatically installs the required packages and their supporting dependencies.

You do not need to install every supporting package manually.

### Verify the Installation

Run:

```powershell
py -m pip list
```

You should find PySide6 and Matplotlib in the installed package list.

You can also verify them directly:

```powershell
py -c "import PySide6, matplotlib; print('Dependencies installed successfully.')"
```

---

## 11. Run the Application

After installing all dependencies, make sure:

- You are inside the main project folder.
- Your virtual environment is activated.
- The required dependencies are installed.

Run the application:

```powershell
py main.py
```

The Disk Scheduling Simulator desktop application should now launch.

### Basic Application Workflow

1. Open the application.
2. Navigate to the Simulator page.
3. Enter the disk configuration and request queue.
4. Select one of the six scheduling algorithms.
5. Choose a sweep direction when the selected algorithm requires it.
6. Click the Run button.
7. View the live disk head movement simulation.
8. Use the playback controls to explore individual movements.
9. Review the performance metrics and movement trace.
10. Open the comparison page to compare algorithms.

---

## 12. Run Tests

The project includes automated unit tests to verify algorithm calculations and application functionality.

Make sure the virtual environment is activated and you are in the main project directory.

Run the complete test suite:

```powershell
py -m unittest discover -s tests -v
```

The command runs the tests inside the `tests` directory and displays detailed results.

A successful test run ends with:

```text
OK
```

If a test fails, review its error message before proceeding.

---

## 13. Project Structure

The project is organized into separate folders to keep the algorithms, graphical interface, and tests manageable.

```text
Disk-Scheduling-Simulator/
│
├── algorithms/
│   └── Scheduling algorithm implementations
│
├── gui/
│   └── Graphical interface and simulation components
│
├── tests/
│   └── Automated unit tests
│
├── main.py
│   └── Application entry point
│
├── requirements.txt
│   └── Python dependency requirements
│
├── README.md
│   └── Project documentation
│
└── .gitignore
    └── Files and folders excluded from Git
```

The `.venv` directory is created locally during setup. It is not required to be included in the GitHub repository.

---

## 14. Understanding the Results

The simulator presents information about disk head movement and algorithm performance.

### Total Head Movement

Total head movement is calculated by adding the absolute distance travelled between consecutive head positions.

For example:

```text
Initial Head: 50
Next Request: 80
Next Request: 30

Total Head Movement:
|80 - 50| + |30 - 80|
= 30 + 50
= 80 cylinders
```

### Average Head Movement

Average head movement is calculated as:

```text
Average Head Movement =
Total Head Movement / Number of Requests
```

### Boundary and Circular Movement

For SCAN and C-SCAN, movement towards disk boundaries is included where applicable.

For C-SCAN and C-LOOK, the circular return movement is represented in the simulation. The simulator distinguishes circular movement from servicing a disk request.

**Note:** Total head movement is a distance measurement in cylinders. It is not the same as actual disk seek time.

---

## 15. Troubleshooting

### Problem 1: Python Command Not Recognized

Try:

```powershell
py --version
```

If Python is not installed, download and install it from:

https://www.python.org/downloads/

Make sure **Add Python to PATH** is enabled during installation.

### Problem 2: Virtual Environment Activation Error

Run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Problem 3: Module Not Found

Make sure the virtual environment is activated and reinstall the dependencies:

```powershell
py -m pip install -r requirements.txt
```

### Problem 4: Application Does Not Start

Check that you are in the directory containing `main.py`.

Then run:

```powershell
py main.py
```

If an error appears, read the complete error message in the terminal.

### Problem 5: Dependencies Are Not Installing

Upgrade pip:

```powershell
py -m pip install --upgrade pip
```

Then try:

```powershell
py -m pip install -r requirements.txt
```

Also check your internet connection.

### Problem 6: Wrong Python Interpreter in VS Code

1. Open the VS Code Command Palette using `Ctrl + Shift + P`.
2. Search for **Python: Select Interpreter**.
3. Select the interpreter inside the project's `.venv` folder.
4. Open a new terminal.
5. Activate the virtual environment if needed.

---

## 16. Technologies Used

| Technology | Usage |
|---|---|
| Python | Core programming language |
| PySide6 | Desktop GUI development |
| Matplotlib | Graphs and visualizations |
| unittest | Automated testing |
| Visual Studio Code | Development environment |
| Git and GitHub | Version control and project hosting |

---

## 17. Academic Information

**Project Title:** Disk Scheduling Simulator  
**Subject:** Operating Systems  
**University:** Salim Habib University  
**Department:** Computer Science

### Project Team

| Team Member | Student ID |
|---|---|
| Iman Riaz | F24CSC043 |
| Mayur Shahani | F24CSC031 |
| M. Aaraaf | F24CSC039 |

**Instructor:** Miss Mahjabeen

---

## Final Note

Follow the installation instructions in the given order. Once Python, the project dependencies, and the virtual environment are correctly configured, you can launch the application using:

```powershell
py main.py
```

Enjoy exploring and comparing disk scheduling algorithms!