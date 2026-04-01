\# ⬡ LaTeX Resume Forge



An AI-powered desktop resume builder that generates professional, 

compilable LaTeX resumes using the Anthropic Claude API.



\## ✨ Features

\- 🤖 AI-powered LaTeX generation via Claude (claude-sonnet)

\- 🎨 Dark-themed GUI with Violet × Red × Black palette (Tkinter)

\- 📑 Tabbed form: Personal Info, Summary, Experience, Education, Skills, Projects, Certs, Languages

\- ⚡ Real-time spinner animation during generation

\- 📋 One-click copy to clipboard

\- 💾 Save output as `.tex` file

\- 🧠 Uses `moderncv` LaTeX class — ATS-friendly output



\## 🛠️ Requirements



\- Python 3.8+

\- `anthropic` Python SDK

\- `tkinter` (usually built-in with Python)



\## ⚙️ Installation

```bash

git clone https://github.com/your-username/latex-resume-forge.git

cd latex-resume-forge

pip install anthropic

```



\## 🚀 Usage

```bash

python resume\_builder.py

```



1\. Enter your \*\*Anthropic API key\*\* and click \*\*Connect\*\*

2\. Fill in your resume details across the tabs

3\. Click \*\*⚡ GENERATE LATEX RESUME\*\*

4\. Copy or save the generated `.tex` file

5\. Compile with `pdflatex` or \[Overleaf](https://overleaf.com)



\## 🔑 Environment Variable (Optional)



Set your API key as an environment variable to auto-fill it:

```bash

export ANTHROPIC\_API\_KEY="sk-ant-..."

```



\## 📦 Project Structure

```

latex-resume-forge/

├── resume\_builder.py   # Main application

├── README.md

└── .gitignore

```



\## 📄 License

MIT

