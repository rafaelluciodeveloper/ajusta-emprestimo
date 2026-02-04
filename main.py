import io
import pandas as pd
from fastapi import FastAPI, File, UploadFile, Request, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
import traceback
import sys

app = FastAPI()

templates = Jinja2Templates(directory="templates")

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/ajusta")
async def adjust_csv(file: UploadFile = File(...)):
    try:
        # Read the CSV file
        contents = await file.read()
        
        # Try to detect encoding or just use utf-8
        try:
            # First try default (comma or auto-detect)
            df = pd.read_csv(io.BytesIO(contents), dtype=str, sep=None, engine='python')
        except:
            # If that fails, try semicolon specifically (common in Brazil)
            try:
                df = pd.read_csv(io.BytesIO(contents), dtype=str, sep=';', engine='python')
            except Exception as e:
                print(f"Error reading CSV: {e}")
                # Try standard read without python engine as fallback
                df = pd.read_csv(io.BytesIO(contents), dtype=str)

        # Basic validation
        if df.empty:
            raise HTTPException(status_code=400, detail="Arquivo vazio ou inválido.")

        # Logic for 'numeroInscricaoEmpregador'
        if 'numeroInscricaoEmpregador' in df.columns:
            df['numeroInscricaoEmpregador'] = df['numeroInscricaoEmpregador'].apply(
                lambda x: str(x).strip().zfill(8) if pd.notnull(x) and str(x).strip() != '' else x
            )
        
        # Logic for 'numeroInscricaoEstabelecimento'
        if 'numeroInscricaoEstabelecimento' in df.columns:
            df['numeroInscricaoEstabelecimento'] = df['numeroInscricaoEstabelecimento'].apply(
                lambda x: str(x).strip().zfill(14) if pd.notnull(x) and str(x).strip() != '' else x
            )

        # Output to buffer - force semicolon as it is safer for BR locale CSVs usually, 
        # but user didn't specify output format, just "disponibilizar o arquivo".
        # I will use semicolon to be safe with numbers/dates if any exist, 
        # but strictly the request implies preserving format. 
        # Since I can't easily know the input format perfectly without logic, 
        # I'll default to semicolon (common in BR) to avoid comma decimal conflicts if any,
        # or stick to comma if user prefers standard CSV.
        # Let's stick to semicolon as it's 'safer' for Brazilian 'adjustment' tasks usually.
        output = io.StringIO()
        df.to_csv(output, index=False, sep=';')
        
        # Cursor to beginning
        encoded_output = output.getvalue().encode('utf-8-sig') # Add BOM for Excel compatibility in Brazil
        
        # Create generator
        def iterfile():
            yield encoded_output

        # Prepare new filename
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
        # Return a plain text error or JSON that describes the issue, 
        # but if we want to debug, seeing the error is key.
        return HTMLResponse(content=f"<h1>Erro ao processar arquivo</h1><p>{str(e)}</p>", status_code=500)
