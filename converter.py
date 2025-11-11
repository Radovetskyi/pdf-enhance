import os
from pathlib import Path
from marker.converters.pdf import PdfConverter
from marker.models import create_model_dict
from marker.output import text_from_rendered

def convert_pdf_to_markdown(pdf_path, output_dir="output"):
    """
    Convert a PDF file to markdown format with extracted images.
    
    Args:
        pdf_path (str): Path to the input PDF file
        output_dir (str): Directory to save the output files
    """
    # Create output directory if it doesn't exist
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)
    
    # Create images subdirectory
    images_dir = Path(output_dir)
    
    print(f"Converting PDF: {pdf_path}")
    print(f"Output directory: {output_path}")
    
    # Initialize converter
    converter = PdfConverter(
        artifact_dict=create_model_dict(),
    )
    
    # Convert PDF
    rendered = converter(pdf_path)
    text, _, images = text_from_rendered(rendered)
    
    # Get the base name of the PDF file for naming output files
    pdf_name = Path(pdf_path).stem
    
    # Save markdown text
    markdown_file = output_path / f"{pdf_name}.md"
    with open(markdown_file, 'w', encoding='utf-8') as f:
        f.write(text)
    print(f"Markdown saved to: {markdown_file}")
    
    # Save images
    if images:
        print(f"Saving {len(images)} images...")
        for image_name, image_obj in images.items():
            image_path = images_dir / image_name
            image_obj.save(image_path)
            print(f"Image saved: {image_path}")
    else:
        print("No images found in the PDF")
    
    return markdown_file, images_dir

if __name__ == "__main__":
    # Convert the PDF file
    pdf_file = "/Users/oleksandr/markdown/arch_paper.pdf"
    markdown_file, images_dir = convert_pdf_to_markdown(pdf_file)
    
    print(f"\nConversion complete!")
    print(f"Markdown file: {markdown_file}")
    print(f"Images directory: {images_dir}")