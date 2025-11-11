from flask import Flask, jsonify, request, redirect
from flask_cors import CORS
from flask_restx import Api, Resource, fields, Namespace
import zipfile
from pathlib import Path

from markdown_to_pdf import markdown_to_pdf
from converter import convert_pdf_to_markdown

app = Flask(__name__)
CORS(app, resources={
    r"/api/*": {
        "origins": "*",
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization", "X-Requested-With"]
    }
})
api = Api(app, 
          title='Document Text Processor API',
          version='1.0',
          description='OCR API microservice',
          doc='/swagger/')

ocr_ns = Namespace('ocr', description = 'OCR for PDF')
health_ns = Namespace('health', description='Health check operations')

api.add_namespace(ocr_ns, path = '/api')
api.add_namespace(health_ns, path = '/api')

ocr_request = api.model('OCR Request', {
    'file': fields.Raw(required=True, description="Compressed file (zip) containing PDF documents"),
    'filename': fields.String(required=True, description="Name of the uploaded file")
})

ocr_response = api.model('OCR Response', {
    'status': fields.String(description='Processing Status'),
    'message': fields.String(description='Response message'),
    'processed_files': fields.List(fields.String, description='List of processed markdown files'),
    'final_pdf_files': fields.List(fields.String, description='List of final processed PDF files'),
    'images_count': fields.Integer(description='Number of extracted images'),
    'output_directory': fields.String(description='Directory containing processed files'),
    'processed_zip': fields.String(description='Base64 encoded zip file with all processed content'),
    'zip_filename': fields.String(description='Name of the zip file')
})

health_response_model = api.model('HealthResponse', {
    'status': fields.String(description='Service status'),
    'service': fields.String(description='Service name')
})

@health_ns.route('/')
class HealthCheck(Resource):
    @api.marshal_with(health_response_model)
    def get(self):
        """Health Check endpoint"""
        return {"status": "healthy", "service": "enhance_with_ai_service"}

@app.route("/webhook", methods=["POST"])
def webhook():
    """Legacy webhook endpoint"""
    return jsonify({"message": "Webhook received"})

@ocr_ns.route('/ocr')
class ProcessFileWithOCR(Resource):
    @api.expect(ocr_request)
    @api.marshal_with(ocr_response)
    def post(self):
        """
        Process compressed file containing PDFs and convert them to markdown using OCR
        """
        try:
            # Check if file is present in request
            if 'file' not in request.files:
                return {
                    'status': 'error',
                    'message': 'No file provided',
                    'processed_files': [],
                    'images_count': 0,
                    'output_directory': ''
                }, 400
            
            file = request.files['file']
            filename = request.form.get('filename', file.filename)
            
            if not filename or not filename.endswith('.zip'):
                return {
                    'status': 'error',
                    'message': 'Please provide a valid zip file',
                    'processed_files': [],
                    'images_count': 0,
                    'output_directory': ''
                }, 400
            
            # Create processing directory in current working directory
            import os
            current_dir = Path(os.getcwd())
            processing_dir = current_dir / 'processing_temp'
            processing_dir.mkdir(exist_ok=True)
            
            try:
                # Save uploaded file
                zip_path = processing_dir / filename
                file.save(str(zip_path))
                
                # Extract zip file
                extract_dir = processing_dir / 'extracted'
                extract_dir.mkdir()
                
                with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                    zip_ref.extractall(extract_dir)
                
                # Find PDF files in extracted directory
                pdf_files = list(extract_dir.rglob('*.pdf'))
                
                if not pdf_files:
                    return {
                        'status': 'error',
                        'message': 'No PDF files found in the compressed archive',
                        'processed_files': [],
                        'images_count': 0,
                        'output_directory': ''
                    }, 400
                
                # Create output directory in current working directory
                output_dir = current_dir / 'processed_output'
                output_dir.mkdir(exist_ok=True)
                
                processed_files = []
                total_images = 0
                
                # Process each PDF file
                for pdf_file in pdf_files:
                    try:
                        print(f"Processing PDF: {pdf_file}")
                        
                        # Convert PDF to markdown
                        markdown_file, images_dir = convert_pdf_to_markdown(
                            str(pdf_file), 
                            str(output_dir)
                        )
                        
                        processed_files.append(str(markdown_file))
                        
                        # Count images
                        if Path(images_dir).exists():
                            image_count = len(list(Path(images_dir).glob('*.jpeg')))
                            total_images += image_count
                        
                        # Convert markdown back to PDF
                        pdf_name = Path(pdf_file).stem
                        final_pdf_path = output_dir / f"{pdf_name}_processed.pdf"
                        
                        print(f"Converting markdown back to PDF: {final_pdf_path}")
                        markdown_to_pdf(
                            str(markdown_file),
                            str(final_pdf_path),
                            str(images_dir)
                        )
                        
                        print(f"Final PDF saved: {final_pdf_path}")
                        
                    except Exception as e:
                        print(f"Error processing {pdf_file}: {str(e)}")
                        continue
                
                if not processed_files:
                    return {
                        'status': 'error',
                        'message': 'Failed to process any PDF files',
                        'processed_files': [],
                        'images_count': 0,
                        'output_directory': ''
                    }, 500
                
                # Create a zip file with all processed content in the output directory
                result_zip_path = output_dir / 'processed_results.zip'
                with zipfile.ZipFile(result_zip_path, 'w') as result_zip:
                    # Add markdown files
                    for markdown_file in processed_files:
                        if Path(markdown_file).exists():
                            result_zip.write(markdown_file, Path(markdown_file).name)
                    
                    # Add final PDF files
                    for pdf_file in output_dir.glob('*_processed.pdf'):
                        result_zip.write(pdf_file, pdf_file.name)
                        print(f"Added to zip: {pdf_file.name}")
                    
                    # Add images
                    if output_dir.exists():
                        for image_file in output_dir.glob('*.jpeg'):
                            result_zip.write(image_file, image_file.name)
                
                # Read the zip file content
                with open(result_zip_path, 'rb') as f:
                    zip_content = f.read()
                
                # Encode to base64 for JSON response
                import base64
                zip_base64 = base64.b64encode(zip_content).decode('utf-8')
                
                # Count final PDF files
                final_pdf_files = list(output_dir.glob('*_processed.pdf'))
                
                print(f"All files saved to: {output_dir.absolute()}")
                print(f"Zip file created: {result_zip_path.absolute()}")
                
                return {
                    'status': 'success',
                    'message': f'Successfully processed {len(processed_files)} PDF files and created {len(final_pdf_files)} final PDFs',
                    'processed_files': processed_files,
                    'final_pdf_files': [str(f) for f in final_pdf_files],
                    'images_count': total_images,
                    'output_directory': str(output_dir.absolute()),
                    'processed_zip': zip_base64,
                    'zip_filename': 'processed_results.zip'
                }
                
            finally:
                # Clean up processing directory but keep output directory
                import shutil
                if processing_dir.exists():
                    shutil.rmtree(processing_dir)
                    print(f"🧹 Cleaned up processing directory: {processing_dir}")
                
        except zipfile.BadZipFile:
            return {
                'status': 'error',
                'message': 'Invalid zip file format',
                'processed_files': [],
                'images_count': 0,
                'output_directory': ''
            }, 400
            
        except Exception as e:
            return {
                'status': 'error',
                'message': f'Processing failed: {str(e)}',
                'processed_files': [],
                'images_count': 0,
                'output_directory': ''
            }, 500

# Add routes after all API definitions
@app.before_request
def redirect_root_to_swagger():
    """Redirect root to Swagger UI"""
    if request.endpoint is None and request.path == '/':
        return redirect('/swagger/')

@app.route("/swagger", methods=["GET"])
def swagger_redirect():
    """Direct Swagger redirect"""
    return redirect('/swagger/')

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 8090))
    debug = os.environ.get("FLASK_ENV") != "production"
    app.run(host="0.0.0.0", port=port, debug=debug)