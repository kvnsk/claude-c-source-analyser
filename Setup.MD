Use npm in the frontend:

cd /home/kvnsk/projects/AI-Studio-projects2/claude-c-source-analyser/frontend
npm install
npm run dev

Use pip in the backend:

cd /home/kvnsk/projects/AI-Studio-projects2/claude-c-source-analyser/backend
source venv/bin/activate   # if you use a venv
pip install -r requirements.txt
uvicorn main:app --reload --host 127.0.0.1 --port 8000