from fastapi import FastAPI, File, UploadFile, HTTPException, status, Depends
from fastapi.security import APIKeyHeader
import base64
import os
import cups

app = FastAPI()

# Initialize CUPS connection
conn = cups.Connection()

# look here https://github.com/OpenPrinting/pycups/blob/e5acbd887ea8379bb0a8424559428b62b0e8e6c8/cupsconnection.c to know
# how to call conn
# ini juga penting https://www.cs.utexas.edu/facilities/documentation/command-line-printing-options -> semoga berhasil untuk 
# scaling photo


header_scheme = APIKeyHeader(name="x-pass")
def validate_key(key: str = Depends(header_scheme)):
    x_pass = os.environ.get("X_PASS")
    if x_pass and key == x_pass:
        return key

    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="x-pass not valid")

@app.post("/print")
async def print_image(key: str = Depends(validate_key), file: UploadFile = File(...)):
    # Read the image file
    contents = await file.read()
    
    # Save the image to a temporary file
    temp_path = os.path.join(os.getcwd(), f"{file.filename}")
    with open(temp_path, "wb") as f:
        f.write(contents)
    
    try:
        # Start printing job
        printer_name = conn.getDefault()  # Use default printer
        print_job_id = conn.printFile(printer_name, temp_path, file.filename, {})
        
        return {
            "message": "Printing started",
            "job_id": print_job_id
        }
    except cups.IPPError as e:
        os.remove(temp_path)  # Clean up temporary file
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
    
    finally:
        os.remove(temp_path)  # Clean up temporary file

@app.get("/check-job/{job_id}")
async def check_job_status(key: str = Depends(validate_key), job_id: int = 0):
    """
    Check the status of a printing job by its ID.
    """
    try:
        job_attributes = conn.getJobAttributes(job_id)
        printer_name = job_attributes["job-printer-uri"]
        return {
                "message": "Printing status",
                "printer_name": printer_name,
                "job_id": job_id,
                "status": job_attributes["job-state-reasons"]
                }
    except cups.IPPError as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=1234)

