import sys
from pypdf import PdfReader

if len(sys.argv) != 2:
    print("Usage: python pdf_field_finder.py <pdf_file>")
    sys.exit(1)

reader = PdfReader(sys.argv[1])
fields = reader.get_fields()

print(f"Found {len(fields)} fields\n")

for field_name, field_info in fields.items():
    print(field_name)