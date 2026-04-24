import io
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, File, UploadFile, Request, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
import traceback
import sys

app = FastAPI()

templates = Jinja2Templates(directory="templates")
_BASE = Path(__file__).resolve().parent


@app.get("/logo.webp", name="logo")
async def serve_logo():
    return FileResponse(_BASE / "templates" / "logo.webp", media_type="image/webp")

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/ajusta")
async def adjust_csv(file: UploadFile = File(...)):
    try:
        contents = await file.read()

        try:
            df = pd.read_csv(io.BytesIO(contents), dtype=str, sep=None, engine='python')
        except:
            try:
                df = pd.read_csv(io.BytesIO(contents), dtype=str, sep=';', engine='python')
            except Exception as e:
                print(f"Error reading CSV: {e}")
                df = pd.read_csv(io.BytesIO(contents), dtype=str)

        if df.empty:
            raise HTTPException(status_code=400, detail="Arquivo vazio ou inválido.")

        if 'numeroInscricaoEmpregador' in df.columns:
            df['numeroInscricaoEmpregador'] = df['numeroInscricaoEmpregador'].apply(
                lambda x: str(x).strip().zfill(8) if pd.notnull(x) and str(x).strip() != '' else x
            )

        if 'numeroInscricaoEstabelecimento' in df.columns:
            df['numeroInscricaoEstabelecimento'] = df['numeroInscricaoEstabelecimento'].apply(
                lambda x: str(x).strip().zfill(14) if pd.notnull(x) and str(x).strip() != '' else x
            )

        if 'cpf' in df.columns:
            df['cpf'] = df['cpf'].apply(
                lambda x: str(x).strip().zfill(11) if pd.notnull(x) and str(x).strip() != '' else x
            )

        output = io.StringIO()
        df.to_csv(output, index=False, sep=';')

        encoded_output = output.getvalue().encode('utf-8-sig')

        def iterfile():
            yield encoded_output

        original_filename = file.filename
        if original_filename.lower().endswith('.csv'):
            new_filename = original_filename[:-4] + '.CORRIGIDO.csv'
        else:
            new_filename = original_filename + '.CORRIGIDO.csv'

        headers = {
            'Content-Disposition': f'attachment; filename="{new_filename}"'
        }

        return StreamingResponse(iterfile(), media_type="text/csv", headers=headers)

    except Exception as e:
        traceback.print_exc()
        return HTMLResponse(content=f"<h1>Erro ao processar arquivo</h1><p>{str(e)}</p>", status_code=500)
