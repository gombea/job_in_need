# job_in_need
Python with django frame work project

## AI Job Assistant

The Django project includes an authenticated, database-backed chatbot with optional local Ollama generation.

- Supported live-data queries include active job search, fresher/location/skill searches, application history, and admin statistics.
- Admin-only statistics require the existing session login for the `admin` account.
- The assistant does not execute SQL or Python, and database records are sent to the model only through a structured context.
- The application uses normal Django ORM queries and has controlled fallbacks when Ollama is unavailable.

### Run

```powershell
cd C:\Users\VAISHNAVI\Desktop\Job_in_need\Job_i_need
python -m pip install -r ..\requirements.txt
python manage.py migrate
python manage.py runserver
```

Open `http://127.0.0.1:8000`, sign in, then use the AI button at the bottom-right.

### Optional Ollama setup

Install Ollama and pull a small model only when local hardware/storage is suitable. A 1.5B-class model is a reasonable starting point but can require roughly 1-2 GB of disk/model storage and several hundred MB to several GB of memory depending on quantization.

```powershell
ollama pull qwen2.5:1.5b
$env:OLLAMA_MODEL="qwen2.5:1.5b"
$env:OLLAMA_ENDPOINT="http://localhost:11434/api/generate"
python manage.py runserver
```

On Linux/macOS, export the same variables with `export` instead of `$env:`. If Ollama is unavailable or not installed, supported database queries continue to use controlled fallbacks.
