from assistant_skills import *
from tempfile import TemporaryDirectory
from docx import Document
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject,NameObject,DecodedStreamObject
with TemporaryDirectory() as d:
    folder=Path(d);sample='Project deadline is Friday at 5 PM.'
    (folder/'a.txt').write_text(sample)
    doc=Document();doc.add_paragraph(sample);doc.save(folder/'a.docx')
    pdf=PdfWriter();page=pdf.add_blank_page(width=500,height=500)
    N=NameObject
    page[N('/Resources')]=DictionaryObject({N('/Font'):DictionaryObject({N('/F1'):DictionaryObject({N('/Type'):N('/Font'),N('/Subtype'):N('/Type1'),N('/BaseFont'):N('/Helvetica')})})})
    st=DecodedStreamObject();st.set_data(('BT /F1 12 Tf 40 450 Td ('+sample+') Tj ET').encode());page[N('/Contents')]=pdf._add_object(st)
    pdf.write(folder/'a.pdf')
    for f in folder.iterdir():
        assert sample in summary(extract(f));print(f.suffix,'passed')
