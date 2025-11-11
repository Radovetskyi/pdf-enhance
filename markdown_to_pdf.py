import os
import shutil
from pathlib import Path
from markdown_pdf import MarkdownPdf, Section

def markdown_to_pdf(markdown_file, pdf_file, images_dir="output"):
    """
    Convert markdown to PDF with proper image handling.
    
    Args:
        markdown_file (str): Path to the markdown file
        pdf_file (str): Path where the PDF should be saved
        images_dir (str): Directory containing the images referenced in markdown
    """
    # Read the markdown content
    with open(markdown_file, "r") as f:
        markdown = f.read()
    
    # Copy images from images_dir to current directory for PDF generation
    images_path = Path(images_dir)
    if images_path.exists():
        print(f"Copying images from {images_dir} to current directory...")
        for image_file in images_path.glob("*.jpeg"):
            dest_path = Path(image_file.name)
            if not dest_path.exists():
                shutil.copy2(image_file, dest_path)
                print(f"Copied: {image_file.name}")
    
    # Create PDF
    pdf = MarkdownPdf(toc_level=0)  # Disable table of contents to avoid hierarchy issues
    pdf.add_section(Section(markdown))
    pdf.save(pdf_file)
    print(f"PDF file saved to {pdf_file}")
    
    # Clean up copied images
    if images_path.exists():
        print("Cleaning up temporary image files...")
        for image_file in images_path.glob("*.jpeg"):
            dest_path = Path(image_file.name)
            if dest_path.exists():
                dest_path.unlink()
                print(f"Removed: {image_file.name}")

if __name__ == "__main__":
    # Use the markdown file from output directory which has proper image references
    markdown_file = "/Users/oleksandr/markdown/output/doc.md"
    pdf_file = "/Users/oleksandr/markdown/doc_test.pdf"
    images_dir = "/Users/oleksandr/markdown/output"
    markdown_to_pdf(markdown_file, pdf_file, images_dir)
