from pypdf import PdfReader

reader = PdfReader("required_forms/532b-web.pdf")

fields = reader.get_fields()

print(f"Found {len(fields)} fields\n")

for field_name, field_info in fields.items():
    print(field_name)