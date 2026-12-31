import os
os.environ['SECRET_KEY'] = 'test-secret-key'

from app.services.pdf_service import PDFService

service = PDFService()

# Test 1: Short notice
text = 'Short notice.'
chunks = service.extract_chunks(text)
print('Short notice:', len(chunks), 'chunks')
for c in chunks:
    print(f'  Chunk {c["chunk_index"]}: {repr(c["text"])}')

# Test 2: Long text
text = 'This is a rule. ' * 200
chunks = service.extract_chunks(text)
print('Long text:', len(chunks), 'chunks')