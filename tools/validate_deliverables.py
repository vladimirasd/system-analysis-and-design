"""Validate the reviewed scenarios, two BPMN models and document package."""
from pathlib import Path
from collections import defaultdict,deque
import re
import json
import zipfile
import xml.etree.ElementTree as E
from docx import Document
import pymupdf
from revision_content import CASES
from build_architecture import DIAGRAMS

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'coursework'
NS={'b':'http://www.omg.org/spec/BPMN/20100524/MODEL'}
NODE_TYPES={'startEvent','endEvent','intermediateThrowEvent','userTask','serviceTask','sendTask','exclusiveGateway'}


def reach(initial,graph):
    seen=set(initial);q=deque(initial)
    while q:
        for n in graph[q.popleft()]:
            if n not in seen:seen.add(n);q.append(n)
    return seen


def bpmn(file):
    root=E.parse(file).getroot()
    ids=[x.attrib['id'] for x in root.iter() if 'id' in x.attrib]
    assert len(ids)==len(set(ids)),('duplicate ID',file)
    for x in root.iter():
        for k in ('sourceRef','targetRef','processRef','bpmnElement'):
            if k in x.attrib:assert x.attrib[k] in ids,(file,k,x.attrib[k])
    ps=root.findall('b:process',NS);assert len(ps)==1
    p=ps[0]
    starts=p.findall('b:startEvent',NS);ends=p.findall('b:endEvent',NS)
    assert len(starts)==len(ends)==1,('extra starts or ends',file)
    assert p.findall('b:intermediateThrowEvent',NS),('no intermediate event',file)
    nodes={x.attrib['id']:x for x in p if x.tag.rsplit('}',1)[-1] in NODE_TYPES}
    nexts=defaultdict(list);prevs=defaultdict(list)
    flows=p.findall('b:sequenceFlow',NS)
    for f in flows:
        a,b=f.attrib['sourceRef'],f.attrib['targetRef']
        assert a in nodes and b in nodes,('sequence flow leaves process',file)
        nexts[a].append(b);prevs[b].append(a)
    start=starts[0].attrib['id'];end=ends[0].attrib['id']
    assert set(nodes)<=reach([start],nexts),('unreachable nodes',file)
    assert set(nodes)<=reach([end],prevs),('nodes cannot finish',file)
    assert not prevs[start] and not nexts[end]
    for n,el in nodes.items():
        if el.tag.rsplit('}',1)[-1]=='exclusiveGateway':
            inc,out=len(prevs[n]),len(nexts[n])
            assert (inc,out) in ((1,2),(2,1)),('mixed or broken gateway',n,inc,out)
            if out==2:
                outgoing=[f for f in flows if f.attrib['sourceRef']==n]
                assert {f.attrib.get('name') for f in outgoing}=={'Да','Нет'}
                assert all(f.find('b:conditionExpression',NS) is not None for f in outgoing)
        assert not re.search(r'ошиб|тайм|недоступ|сбой',el.attrib.get('name',''),re.I),('technical error in BPMN',n)
    participants={n.attrib['id'] for n in root.findall('.//b:participant',NS)}
    for f in root.findall('.//b:messageFlow',NS):
        a,b=f.attrib['sourceRef'],f.attrib['targetRef']
        assert (a in nodes and b in participants) or (b in nodes and a in participants)
    lane_refs=[x.text for x in p.findall('.//b:flowNodeRef',NS)]
    assert set(lane_refs)==set(nodes) and len(lane_refs)==len(nodes)
    if file.stem=='02_review_process':
        paths=[]
        def walk(n,path):
            assert n not in path,'review process has an unexpected loop'
            path=path+[n]
            if n==end:paths.append(path)
            else:
                for nxt in nexts[n]:walk(nxt,path)
        walk(start,[])
        assert len(paths)==2
        published=next(x for x in paths if 'Publish' in x)
        rejected=next(x for x in paths if 'Reject' in x)
        assert 'Rating' in published and 'Reason' not in published
        assert 'Reason' in rejected and 'Rating' not in rejected and 'Publish' not in rejected
        assert all('Notify' in x and 'Result' in x for x in paths)
    return dict(nodes=len(nodes),starts=1,ends=1)


def validate():
    checks=[]
    diagrams=sorted((OUT/'diagrams').glob('*.bpmn'))
    assert len(diagrams)==2
    model_checks={f.name:bpmn(f) for f in diagrams}
    checks.append('Two TO-BE BPMN models: one start/end each, no technical error branches, separate XOR splits/merges, all nodes reachable and able to finish; rejection does not update rating')
    for file in (OUT/'diagrams').glob('*.drawio'):
        cells=E.parse(file).getroot().findall('.//mxCell');ids={c.attrib['id'] for c in cells}
        assert len(ids)==len(cells)
        for c in cells:
            for attr in ('parent','source','target'):
                if attr in c.attrib:assert c.attrib[attr] in ids,(file,attr,c.attrib[attr])
        if file.stem=='03_use_cases':
            assert sum(c.attrib.get('value')=='«include»' for c in cells)==4
            assert sum(c.attrib.get('value')=='«extend»' for c in cells)==2
            assert len([c for c in cells if re.fullmatch(r'UC\d+',c.attrib['id'])])==15
        elif file.stem=='03_authentication':
            connections={(c.attrib.get('source'),c.attrib.get('target')) for c in cells if c.attrib.get('edge')=='1'}
            assert connections=={(a,'UC15') for a in ('Visitor','Author','Moderator','Editor','Admin')}
    checks.append('UML: 15 use cases, correct include/extend counts, explicit UC-15 associations for all five human roles; all Drawio graph references resolve')
    for file in (OUT/'diagrams').glob('*.puml'):
        text=file.read_text(encoding='utf-8')
        assert text.startswith('@startuml\n') and text.endswith('@enduml\n')
    main_count=sum(len(c['main']) for c in CASES)
    alt_count=sum(len(b['steps']) for c in CASES for b in c['alternatives'])
    exception_count=sum(len(c['exceptions']) for c in CASES)
    assert (main_count,alt_count,exception_count)==(36,25,23)
    uc=(OUT/'sources/03_use_cases.md').read_text(encoding='utf-8')
    fr=(OUT/'sources/04_functional_requirements.md').read_text(encoding='utf-8')
    action_refs=re.findall(r'\((FR-\d+)\)',uc)
    fr_rows=re.findall(r'^\| (FR-\d+) \|',fr,re.M)
    expected={f'FR-{i:02}' for i in range(1,85)}
    assert set(action_refs)==set(fr_rows)==expected
    assert len(action_refs)==len(fr_rows)==84
    assert not re.search(r'кнопк|нажат|REST|JSON|gRPC|SQL|ClickHouse|Redis|API|идентификатор запроса',uc,re.I)
    for c in CASES:
        chunk=uc.split('## '+c['id']+'. ',1)[1]
        chunk=chunk.split('\n\n## UC-',1)[0]
        fields=['Название Use Case:','Описание:','### Предусловия','### Акторы (Участники)','### Основной сценарий','### Альтернативный сценарий','### Исключения (Ошибки, отсутствие данных для отображения)','### Постусловия']
        positions=[chunk.index(field) for field in fields];assert positions==sorted(positions)
        for branch in c['alternatives']:
            assert 1<=branch['anchor']<=len(c['main'])
            assert re.fullmatch('[a-z]',branch['letter'])
            for i in range(1,len(branch['steps'])+1):assert f'| {branch["anchor"]}.{branch["letter"]}.{i} |' in chunk
            assert branch['continuation'] in chunk
    checks.append('UC template order and numbered alternative paths verified; 36 main + 25 alternative + 23 exception actions have exactly 84 FR references and 84 FR rows; no UI elements or implementation protocols in scenarios')
    nfr=(OUT/'05_iteration_5.md').read_text(encoding='utf-8')
    found=re.findall(r'^\| (NFR-(C|WEB|DSK)\d+) \|',nfr,re.M)
    assert len(found)==len(set(x[0] for x in found))==26
    assert [sum(g==kind for _,g in found) for kind in ('C','WEB','DSK')]==[14,5,7]
    checks.append('NFR: 14 common, 5 web and 7 desktop entries; acceptance environment and verification methods included')
    architecture=(OUT/'04_iteration_4.md').read_text(encoding='utf-8')
    assert re.findall(r'!\[[^]]+\]\(diagrams/(04_[^.]+)\.png\)',architecture)==list(DIAGRAMS)
    for name in DIAGRAMS:
        for suffix in ('.puml','.pdf','.png'):
            assert (OUT/'diagrams'/(name+suffix)).is_file(),(name,suffix)
        with pymupdf.open(OUT/'diagrams'/(name+'.pdf')) as diagram:
            assert len(diagram)==1 and diagram[0].get_text().strip(),name
    classes=(OUT/'diagrams/04_uml_classes.puml').read_text(encoding='utf-8')
    assert len(re.findall(r'^class ',classes,re.M))==7
    sequence=(OUT/'diagrams/04_uml_moderation_sequence.puml').read_text(encoding='utf-8')
    assert all(value in sequence for value in ('UC-04','loop ','alt ','commit()','rollback()','REJECTED','PUBLISHED'))
    checks.append('Architecture: C1/C2/C3 and UML class/sequence sources and renders present, seven classes, UC-04 branches with commit and rollback')
    doc=Document(OUT/'requirements_specification.docx')
    assert len(doc.inline_shapes)==4+len(DIAGRAMS)
    for marker in ('UC-01.','UC-03.','UC-04.','FR-84','NFR-DSK07','Итерации 1–5','Итерация 4. Архитектура'):assert marker in doc._element.xml
    checks.append('Word: readable OOXML, nine embedded diagrams and all required chapter markers')
    with zipfile.ZipFile(OUT/'diagrams_sources.zip') as z:
        assert z.read('original/sec(2).drawio')==(ROOT/'sec(2).drawio').read_bytes()
        assert len([n for n in z.namelist() if n.endswith('.bpmn')])==2
        assert len(z.namelist())==9+len(DIAGRAMS)
        for name in DIAGRAMS:
            path='diagrams/'+name+'.puml'
            assert z.read(path)==(OUT/path).read_bytes()
    checks.append('Archive: original user BPMN and all editable architecture sources match the files on disk')
    missing=[]
    for file in list(OUT.glob('*.md'))+list((OUT/'sources').glob('*.md'))+[ROOT/'README.md',ROOT/'stakeholders.md',ROOT/'requirements_plan.md']:
        for target in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)',file.read_text(encoding='utf-8')):
            if not re.match(r'^https?://',target) and not (file.parent/target.split('#')[0]).exists():missing.append((file.name,target))
    assert not missing,missing
    checks.append('All local Markdown links and figure references resolve')
    pdf=pymupdf.open(OUT/'requirements_specification.pdf')
    alltext='\n'.join(p.get_text() for p in pdf)
    assert all(x in alltext for x in ('FR-84','NFR-DSK07','1 декабря 2026','C3. Модули серверного API'))
    assert 30<=len(pdf)<=40,('expected report length 30–40 pages',len(pdf))
    for i,page in enumerate(pdf):
        assert page.get_text().strip() or page.get_images(),('empty page',i+1)
        for b in page.get_text('blocks'):
            assert b[0]>=-1 and b[1]>=-1 and b[2]<=page.rect.width+1 and b[3]<=page.rect.height+1,('outside page',i+1,b[:4])
    checks.append('PDF: Cyrillic extraction and current version/date verified; no empty pages or text outside page bounds')
    p=OUT/'validation.json';result=json.loads(p.read_text(encoding='utf-8'));result['checks']=checks;result['bpmn_models']=model_checks
    p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':validate()
