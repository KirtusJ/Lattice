"""Build both field guides from the same visual system and application captures."""
import io
import os
from pathlib import Path
from math import pi, sin, cos
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont as Face
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://github.com/KirtusJ/Lattice'
OUT = Path(os.environ.get('BOOK_OUT', ROOT / 'docs'))
SHOTS = Path(os.environ.get('BOOK_SCREEN', ROOT / 'docs/screens'))
W,H = 612,792
NAVY, INK, GREY, RULE, PAPER = '#081223','#10223B','#415877','#CEDCEE','#F1F6FD'
BLUE,CYAN,VIOLET,AMBER = '#154CA2','#006673','#713293','#884100'
SKY,ICE,IRIS,GOLD = '#93BFFF','#66E7ED','#CAAEFF','#FFCE87'


def fonts():
    for alias, weight in [('Text',425), ('Title',655), ('Code',0)]:
        face = TTFont(ROOT/'frontend/assets'/('inter.woff2' if weight else 'plex.woff2'))
        if weight:
            face = instantiateVariableFont(face, {'wght':weight})
            # Distinct PostScript names prevent deduplication of static instances.
            for entry in face['name'].names:
                if entry.nameID == 6:
                    entry.string = ('Inter-' + alias).encode(entry.getEncoding())
        face.recalcTimestamp = False
        face.flavor = None
        b=io.BytesIO()
        face.save(b)
        b.seek(0)
        pm.registerFont(Face(alias,b))


def box(x,y,w,h,color,r=0):
    c.setFillColor(HexColor(color))
    c.roundRect(x,H-y-h,w,h,r,stroke=0,fill=1)


def line(x,y,u,v,color=RULE,width=.7):
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(width)
    c.line(x,H-y,u,H-v)


def point(x,y,r,col,border=None):
    c.setFillColor(HexColor(col))
    if border:
        c.setStrokeColor(HexColor(border))
        c.setLineWidth(.85)
    c.circle(x,H-y,r,fill=1,stroke=int(bool(border)))


def text(x,y,s,size=11,font='Text',col=INK,right=False):
    width=pm.stringWidth(s,font,size)
    if right:
        x-=width
    if x<0 or x+width>W or y>H-5:
        raise ValueError((s,x,y,width))
    c.setFont(font,size)
    c.setFillColor(HexColor(col))
    c.drawString(x,H-y,s)


def wrap(s,w,size=11,font='Text'):
    words=s.split()
    lines=[]
    row=''
    for word in words:
        candidate=(row+' '+word).strip()
        if pm.stringWidth(candidate,font,size)>w:
            if not row:
                raise ValueError(word)
            lines.append(row)
            row=word
        else:
            row=candidate
    if row:
        lines.append(row)
    return lines


def para(x,y,s,w=516,size=11,lead=16,font='Text',col=GREY):
    for row in wrap(s,w,size,font):
        text(x,y,row,size,font,col)
        y+=lead
    return y


def mark(x,y,scale=1,dark=False):
    ink=SKY if dark else BLUE
    for path in [[(18,2),(32,10),(32,26),(18,34),(4,26),(4,10),(18,2)],
                 [(4,10),(18,18),(32,10)],[(18,18),(18,34)],
                 [(11,6),(11,21),(25,30)],[(25,6),(25,21),(11,30)]]:
        for (i,j),(a,b) in zip(path,path[1:]):
            line(x+i*scale,y+j*scale,x+a*scale,y+b*scale,ink,2*scale)
    point(x+18*scale,y+18*scale,3.7*scale,GOLD if dark else AMBER)


def model(dark):
    palette=(IRIS,SKY,ICE) if dark else (VIOLET,BLUE,CYAN)
    rail='#2B4669' if dark else '#AFC5DE'
    paper=NAVY if dark else PAPER
    sun=GOLD if dark else AMBER
    for k,path in enumerate([[15,16,12,8,14],[10,6,12,18,14],[10,6,12,8,9]]):
        def p(index):
            j,i=divmod(index,5)
            return (306+62*(i-2)-51*(j-2),536+16*(i-2)+21*(j-2)-86*k)
        for n in range(25):
            if n%5:
                line(*p(n-1),*p(n),rail,.7)
            if n>=5:
                line(*p(n-5),*p(n),rail,.7)
            point(*p(n),1.8,rail)
        for a,b in zip(path,path[1:]):
            line(*p(a),*p(b),palette[k],2.1)
        if k:
            x,y=p(12)
            line(x,y,x,y+86,sun,1.7)
        for n in path:
            point(*p(n),5,paper,palette[k])
            point(*p(n),2.3,palette[k])
        point(*p(12),11,paper,sun)
        point(*p(12),5.4,sun)


def begin(kind,sub,subtitle,topics):
    global c,name,number
    name,number=kind,1
    c=Canvas(str(OUT/('Lattice-'+kind+'.pdf')),pagesize=(W,H),invariant=True,pageCompression=1,initialFontName="Text")
    c.setTitle('Lattice | '+name)
    c.setAuthor('Kirtus Justus · Lattice')
    c.setSubject(sub)
    c.bookmarkPage('front')
    c.addOutlineEntry(name,'front')
    dark=kind=='Overview'
    paper,ink,muted,accent=(NAVY,'#FFFFFF','#C8DAF5',GOLD) if dark else (PAPER,INK,GREY,BLUE)
    box(0,0,W,H,paper)
    mark(44,40,1.04,dark)
    text(90,64,'LATTICE    /    '+kind.upper(),10,'Code',ink)
    text(564,64,'KIRTUS JUSTUS',10,'Code',muted,True)
    line(48,96,564,96,'#2C4667' if dark else RULE)
    text(44,179,'Lattice',68,'Title',ink)
    text(48,220,sub,22,'Title',ink)
    text(49,250,subtitle,12,'Text',muted)
    model(dark)
    line(48,661,564,661,'#2C4667' if dark else RULE)
    for j,(num,label) in enumerate(topics):
        x=48+j*176
        text(x,700,'PAGE  '+num,9,'Code',accent)
        text(x,725,label,12,'Title',ink)
        c.linkRect('',num,(x,H-737,x+157,H-680),relative=0,thickness=0)
    c.showPage()


def page(tag,title,lead):
    global number
    number+=1
    label=f'{number:02}'
    c.bookmarkPage(label)
    c.addOutlineEntry(title,label)
    mark(45,28,.64)
    text(76,44,'Lattice',12,'Title')
    text(564,43,name.upper()+'   /   '+tag.upper(),9,'Code',BLUE,True)
    line(48,62,564,62)
    text(47,111,title,27,'Title')
    y=para(48,141,lead,516,12.4,17.5,'Text',GREY)
    line(48,738,564,738)
    text(48,759,'github.com/KirtusJ/Lattice',9,'Code',BLUE)
    c.linkURL(BASE,(48,26,206,47),relative=0,thickness=0)
    text(564,759,label,10,'Code',GREY,True)
    c.linkRect('','front',(519,25,564,49),relative=0,thickness=0)
    return y+14


def end(y):
    print(name,number,'remaining',round(731-y))
    if y>735:
        raise ValueError('Page overrun')
    c.showPage()


def section(y,title,body):
    text(48,y+10,title,14,'Title')
    return para(48,y+32,body)+14


def table(y,rows,w=136):
    for label,desc in rows:
        line(48,y,564,y)
        for n,s in enumerate(wrap(label,w-12,10.4,'Title')):
            text(48,y+20+n*15,s,10.4,'Title',BLUE)
        y=max(y+20+(n+1)*14.5,para(48+w,y+20,desc,516-w,10.6,14.5))+3
    return y+13


def note(y,title,body):
    h=47+len(wrap(body,478,10.6))*15
    box(48,y,516,h,PAPER,7)
    box(48,y+11,2.7,h-22,BLUE)
    text(66,y+21,title,11.4,'Title',BLUE)
    para(66,y+40,body,478,10.6,15,'Text',INK)
    return y+h+12


def code(y,*lines):
    h=22+15*len(lines)
    box(48,y,516,h,NAVY,6)
    for i,row in enumerate(lines):
        assert pm.stringWidth(row,'Code',9.6)<487
        text(63,y+20+15*i,row,9.6,'Code', '#DBEBFF')
    return y+h+20


def picture(y,file,caption,height=302):
    path=SHOTS/file
    if not path.exists():
        path=ROOT/'docs/screens'/file
    asset=ImageReader(str(path))
    w,h=asset.getSize()
    f=min(height/h,516/w)
    x=(W-f*w)/2
    c.drawImage(asset,x,H-y-h*f,w*f,h*f,mask='auto')
    return para(48,y+h*f+16,caption,516,9.3,13,'Text',GREY)+16


def more(y,items):
    line(48,y,564,y)
    x=48
    for title,path in items:
        text(x,y+22,title,10.3,'Title',BLUE)
        w=pm.stringWidth(title,'Title',10.3)
        c.linkURL(BASE+'/blob/main/'+path,(x,H-y-29,x+w,H-y-8),relative=0,thickness=0)
        line(x,y+25,x+w,y+25,'#9BB9DF')
        x+=w+27
    return y+36


def route(y):
    box(48,y,516,127,NAVY,8)
    text(63,y+21,'F I R S T   L I G H T     /     EXACT INPUTS',8.8,'Code',SKY)
    for i,(label,key,caption,accent) in enumerate([
            ('Send invitations','send   /   1','Waiting for the proof',SKY),
            ('Check invitation','proof  /   1','Still says 6 pm',GOLD),
            ('Gallery booking','room   /   1','Now at 7 pm on v2',ICE)]):
        x=65+170*i
        if i<2:
            line(x+7,y+47,x+157,y+47,accent,1.2)
            for d in [-1,1]:
                line(x+151,y+47+d*3,x+157,y+47,accent,1.2)
        point(x,y+47,4,accent)
        text(x,y+69,label,11.7,'Title','#FFFFFF')
        text(x,y+86,key,9.5,'Code',accent)
        text(x,y+106,caption,9.4,'Text','#D6E3F7')
    return y+149


def overview():
    begin('Overview','Keep the work and its reasons together.',
          'A field guide to the board, the graph and the decisions between them.',
          [('02','Opening night'),('04','Save a baseline'),('06','Start a workspace')])
    y=page('Work board','An hour makes a difference',
        'The library moved an exhibition from 6 to 7 pm. The invitations are ready to send. Which work has to change before anyone presses Send?')
    y=picture(y,'opening.png','First Light   /   Seven work items in four columns. The booking and the objection live alongside them as records.')
    y=section(y,'Start with the card that still says 6 pm',
        'Open Check the invitation. The card cites the booking that was current when Mira wrote the proof. The library has since changed the time. Jules has also recorded a disagreement on this particular proof.')
    y=section(y,'Read across the board',
        'Send invitations depends on the proof. The labels can go to print. The photographs are already up. Lattice follows the links you supply. A missing link can leave affected work out of the picture.')
    end(y)
    y=page('Review','A citation can be right too soon',
        'The wording on the invitation matters as much as the source it cites. Follow the arrows from the mailing task to the evidence behind it.')
    y=route(y)
    y=section(y,'01   Check what changed',
        'In Check the invitation, open Review pins. Compare the pinned Gallery booking with the selected one. The room stayed the same. The start moved from 18:00 to 19:00.')
    y=section(y,'02   Change the decision and the input',
        'Keep Gallery booking checked and choose Revise with inputs. Change the proof to “Friday at 7 pm in the east gallery.” Save the revision. Updating citations alone would preserve the 6 pm text.')
    y=section(y,'03   Follow the effect downstream',
        'Open Send invitations and choose Review pins. Compare the proofs. If the mailing instructions still fit, choose Update citations. Otherwise use Revise with inputs to edit them. Check that the new proof and booking are both cited.')
    y=note(y,'What counts as finished?',
        'Move records progress. Review records a finding. Neither action supplies the other. A Done card can still have an input that needs attention.')
    end(y)
    y=page('Baselines','Keep the plan you agreed to',
        'A baseline remembers the selected revisions across a workspace. You can inspect it while newer work continues.')
    y=picture(y,'light.png','The same First Light workspace in the light theme. The selector above the columns switches between live work and saved selections.',254)
    y=table(y,[
        ('Before a change','Choose Save baseline and give it a name you will recognize later, such as “Ready to mail”. Include a short decision record if the reason matters.'),
        ('After a change','Use Move to change a card’s status. The move creates a revision. Work that cited that card can now require review, even if its wording is unchanged.'),
        ('At the next review','Select the saved baseline and choose Compare with live. Inspect the differences, then return to the live board to edit. The earlier selection remains available.')])
    y=para(48,y+4,'A baseline lives inside the workspace. Export the full history for a backup.',516,10.2,14,'Title',BLUE)
    end(y)
    y=page('Visualization','Choose a view for the question',
        'The same records can describe a creative project, a research argument or a physical survey. Decide what a link or a distance means before reading the picture.')
    y=picture(y,'projection.png','Atlas   /   These galaxies look close on a flat projection. Their stored three-dimensional separation exceeds 9,750 kpc. The ruler makes the lost depth visible.',195)
    y=table(y,[
        ('Mesh','Start at a decision. Use Focus to see its neighborhood and Impact to find the selected records that rely on it. Inspect exact pins before revising.'),
        ('Regions','Step through named sections without drawing all the leaves at once. An undrawn link can still matter. Return to the full graph to trace it.'),
        ('Time','Follow edits in file order, compare saved selections or explore an interval in the world described by the data. Each answers a different question.'),
        ('Atlas','Supply a common frame and unit for measured positions. Compare 3D distances with a planar view. Ordinary graph layouts do not establish physical distance.')])
    end(y)
    y=page('Getting started','Start a workspace',
        'Run the editor locally on Linux x86-64 with 64-bit Python 3.11 or later, GNU Make, GCC, binutils, coreutils and gzip. The build works offline from a complete checkout.')
    y=code(y,'git clone https://github.com/KirtusJ/Lattice.git','cd Lattice','make all','./lattice serve --open')
    y=section(y,'Try the example, then start fresh',
        'The editor opens First Light when the workspace file is missing. Stop it with Ctrl+C. Existing files keep their data. Choose Workspace data and create a new workspace for your own project. Give the first card one concrete next action.')
    y=section(y,'Link a claim you might need to revisit',
        'Create a source record with New record. Return to Board. Use Add work to enter a task and choose the source. Keep the relationship specific enough that another person could explain why a change matters.')
    y=section(y,'Choose what leaves the workspace',
        'Use an export for complete history. A handoff carries one result and its cited inputs. Inspect incoming judgments separately and check the contents for private information before sharing.')
    y=note(y,'Deployment boundary',
        'One operator, local files, a loopback server. Author names are labels. Keep the data in a trusted directory. Use separate controls for shared access, sign-off and recovery.')
    y=more(y,[('First Light guide','docs/work.md'),('Specification','docs/Lattice-Specification.pdf'),('Offline examples','docs/example/README.md')])
    end(y)
    c.save()


def specification():
    begin('Specification','Workspace and interface contracts',
          'A reference for operators, integrators and reviewers of local installations.',
          [('02','Data model'),('05','Review semantics'),('08','Integration')])
    y=page('01    /    Workspace','One document, many selections',
        'The interchange unit is one UTF-8 JSON object with format lattice/v1. A local store validates the whole document. All dependency targets must resolve inside it.')
    y=table(y,[
        ('name','Workspace label. A rename changes the document. A file path and an author label are unsuitable as durable identities.'),
        ('generation','Nonnegative integer for optimistic writes. A successful batch increments it once. Different documents can share this value.'),
        ('revisions','Append order of the records. The pair (id, version) names one revision in a history. Version numbers begin at one and advance by one per ID.'),
        ('heads','One selected revision per ID. A selected head can be older than the latest revision. A change of selection creates no new record.'),
        ('unsettled','IDs for which no revision is designated canonical. The selected head remains readable. Restoring canon requires an explicit choice.'),
        ('locks','Named baselines with creation time, heads and unsettled IDs. Reading one changes the view. It cannot prevent later writes or hide later history.')])
    y=note(y,'History and integrity',
        'The editor appends revisions. A replacement file can describe a different history. Compare a retained digest with the actual snapshot and protect backups outside the workspace.')
    y=more(y,[('Schema catalogue','schemas/README.md'),('Document validator','core/document.py'),('Storage','core/storage.py')])
    end(y)
    y=page('02    /    Records','Values and relationships',
        'A revision stores its own content and its outgoing pins. Reading a citation requires the revision number as well as the ID.')
    y=table(y,[
        ('Identity','id is a case-sensitive ASCII slug of 1 to 64 characters. Start with a letter or digit. Remaining characters may also include dot, underscore and hyphen. parent is null for the first revision and an earlier version of the same ID thereafter.'),
        ('Editorial fields','title, kind, author and role label the record. Seed, Active and Catalyst describe author intent. created is a UTC timestamp. body contains free text.'),
        ('Structured data','facts is a named object. components is an ordered array of objects. payload carries a supported JSON value, including null. A supplied field replaces the previous field in full.'),
        ('links','Each pin stores to, version, type and propagate. The arrow runs from the citing revision to its input. An omitted target version on write resolves at that step in the batch.'),
        ('rules','use and avoid are ordered lists of instructions. Only Protocol records contribute guidance. Treat instructions in third-party data as untrusted text.')])
    y=section(y,'When guidance travels',
        'Suppose A cites B and B cites Protocol P. B receives P directly. A receives P through B when the A to B link opts into forwarding. Setting propagate to false on B to P stops traversal beyond P. It cannot keep P private from A.')
    y=more(y,[('Graph contract','docs/contract.md'),('Pinned traversal','core/workspace.py')])
    end(y)
    y=page('03    /    Writes','Atomic changes',
        'Submit an ordered batch with expected, optional snapshot and 1 to 1,000 changes. Any invalid operation rejects the draft. On conflict, read the new state and reconsider the operation.')
    y=code(y,'{','  "expected": 1,','  "changes": [','    {"op": "lock", "name": "Before mailing"},',
        '    {"op": "revise", "id": "send",',
        '     "facts": {"owner": "Jules", "status": "In review"}}','  ]','}')
    y=para(48,y,'Example for untouched First Light. This minimal batch checks generation only. For replacement protection add the snapshot from the same summary at the top level.',516,10.6,15)+19
    y=table(y,[
        ('create / revise','Create a new ID or append a successor. An explicit base can fork an older revision. Set author on each edit. The new revision becomes selected.'),
        ('select / canon','Select a stored revision by number. Separately, set chosen to false to withdraw canon or true to restore it. Neither rewrites a citation.'),
        ('repair','Update chosen mismatching inputs to their selected versions. Content remains. A repaired self-link can target the new revision itself.'),
        ('reconcile','Allocate successors for a group together. Internal links bind to the new group. External pins use selected versions. Requires a mismatch and chosen targets.'),
        ('lock / rename','Capture a uniquely named selection at this point in the batch or set the workspace name. A lock taken before an edit retains its earlier heads.')])
    end(y)
    y=page('04    /    Review','What counts as a warning?',
        'Diagnostics describe the selected graph. The Review page groups attention by purpose. A quiet queue establishes neither truth nor agreement.')
    y=table(y,[
        ('Direct','An input differs from its selected head or its target has no canon. Rolling a head backwards can create drift just as a newer selection can.'),
        ('Indirect','A path leads to a direct warning. Graph risk is one for direct exposure and increases by the shortest distance to one. Zero means no such path was detected.'),
        ('Historical','A selected, bound assessment addresses a different subject revision and both selections have canon. Keep the original pin. Its raw diagnostic remains available.'),
        ('Open checks','Includes direct changes outside historical reviews, unsettled records, detached or pending judgments and current Revisit or Disagree outcomes.'),
        ('Topology','Cycles and isolated records warrant context. An independent task can legitimately have no links. Overlap with an open check is possible.')])
    y=section(y,'Binding a judgment',
        'An Assessment needs a nonblank body and one lattice/review/v1 component with exactly type, subject, version and outcome. Its sole link must match the subject and version, use reviews and set propagate to false. The subject must predate the first judgment. Changing the subject pin detaches the judgment.')
    y=note(y,'Human decisions stay separate',
        'Reviewed records a judgment. It cannot confer canon, resolve another person’s disagreement or erase a dependency warning.')
    end(y)
    y=page('05    /    Workflow','Board semantics',
        'Each selected record of kind Work item contributes one card. A baseline board uses its saved selection. Other record kinds remain available through the rest of the workbench.')
    y=code(y,'"kind": "Work item",','"facts": {"status": "In review", "owner": "Mira"}')
    y=table(y,[
        ('Status','Use To do, In progress, In review or Done with the spelling shown. Missing and unfamiliar values appear as Unclassified. The optional owner is text.'),
        ('Move','A confirmed move is a revision. The card retains the other facts, content, role and pins. An unsettled card needs a canon choice first. Saved selections are read-only views.'),
        ('Dependencies','A board move can create downstream drift because the revision changed. Pin a separate decision record if progress alone should not disturb a consumer.'),
        ('Review','A status change creates no assessment. An existing judgment stays attached to its original revision. A replacement needs its own review.'),
        ('Limits','These lanes describe work. An owner is a label. The board has no identity service, automatic authorization, enforced approval gate or workload limit.')])
    y=note(y,'Test the workflow',
        'On a new First Light copy, save a baseline, move Send invitations to In review and reopen the baseline. The saved card remains in To do. Compare with live to inspect the new revision.')
    y=more(y,[('Worked scenario','docs/work.md'),('Board projection','core/board.py'),('Browser checks','test/board_browser.py')])
    end(y)
    y=page('06    /    Projections','Space, structure and time',
        'Each view selects information. Choose a view and a selection together. Return to a specific revision to inspect the source.')
    y=table(y,[
        ('Mesh and Field','Layout can be automatic. An optional lattice/placement/v1 component carries normalized coordinates and a featured preference. Field can group points and sample edges. Neither establishes physical scale.'),
        ('Regions','The section component supplies a named path. Frames show up to 16 records and groups. The other-pin count includes outgoing pins beyond the visible frame and excess parallel pins for a drawn pair.'),
        ('Atlas','A lattice/metric/v1 component names space, unit, frame, xyz, radius, measure, source and priority. Use one common frame and unit for up to 4,096 placements. A null radius marks unknown size.'),
        ('Flat views','A flat layout can show graph connections. In Atlas, a planar chart can preserve all centre distances for coplanar data. Axis projections can hide depth. Check the 3D result before interpreting a short gap.'),
        ('Revision step','A prefix of stored revisions uses the latest included revision per ID. Even the last step can differ from live heads after rollback. Unsaved changes to canon cannot be reconstructed from this order.'),
        ('World tick','The optional lattice/time/v1 interval includes both endpoints. World time operates on selected live records. Hidden endpoints can remove links from the slice and change apparent exposure.')])
    y=note(y,'Selection rule',
        'Use one of step, tick or lock for a slice. Omit all three for live work. Only a saved baseline can recover its recorded historical selection and canon choices.')
    y=more(y,[('Atlas','docs/atlas.md'),('Regions','docs/sections.md'),('Time','docs/volume.md'),('Placement','docs/placement.md')])
    end(y)
    y=page('07    /    Integration','CLI and MCP',
        'The CLI and the local MCP server share query and storage logic. Run these commands from a built checkout using a fresh destination.')
    y=code(y,'export LATTICE_DB="$PWD/light.sqlite"','./lattice init --sample first-light','./lattice summary','./lattice --pretty trace send','./lattice --pretty review-context send','./lattice mcp')
    y=section(y,'Read a selection',
        'The final command starts an MCP process on standard input and output. Negotiate 2025-11-25 or 2025-06-18. Send one JSON-RPC message per line. Discover the tools and schemas with tools/list. The server exposes 16 read tools by default.')
    y=table(y,[
        ('lattice_summary','Read generation and snapshot together. Capture both values before constructing an edit. Use lattice_show for a particular ID and revision.'),
        ('lattice_apply','Only available with mcp --allow-write. Pass expected, snapshot and changes. On a conflict, fetch the new summary and compare before retrying.'),
        ('Transport','Successful tools carry generation and value as structured content and JSON text. Check isError before consumption. Protocol errors use JSON-RPC errors.'),
        ('Bounds','The input limit is 16 MiB including the JSON-RPC envelope. A 2 MiB read payload cap applies before framing. For an oversized workspace resource, expect -32010 and use CLI export.')])
    y=more(y,[('Integration guide','docs/integration.md'),('MCP server','core/mcp_stdio.py'),('CLI','core/cli.py')])
    end(y)
    y=page('08    /    Exchange','A packet and its review context',
        'A publication can cite an input that someone has challenged. Outgoing citations alone cannot answer who disagreed with a particular revision.')
    y=route(y)
    y=code(y,'./lattice packet send > send.packet.json','./lattice check-packet send.packet.json --against','./lattice review-context send > send.reviews.json')
    y=table(y,[
        ('Packet','The output and its reachable exact inputs carry a digest, guidance and warnings about selections. Use --against with the matching source workspace. A zero warning count conveys no approval.'),
        ('Review context','Match packetSha256 to the packet’s sha256. Inspect judgments for the exact output and inputs. Only selected, bound assessments qualify. Check both noCanon and subjectNoCanon. Treat reasons as potentially private.'),
        ('Cost','Each command defaults to a 65,536-byte result budget. Request a larger budget when necessary. Use the same root, revision, baseline and state for both reads.')])
    y=note(y,'Integrity boundary',
        'These SHA-256 values detect changes relative to a trusted value. Anyone able to replace a file can recompute a digest. No author identity is authenticated.')
    end(y)
    y=page('09    /    Operation','Limits and recovery',
        'Use one local operator and trusted storage on Linux x86-64. Keep a full export outside the working directory and rehearse recovery before relying on it.')
    y=table(y,[
        ('Workspace','16 MiB encoded, at most 25,000 revisions, 200,000 stored links and 1,000 baselines. History counts toward these limits. Whole-document validation can dominate write latency.'),
        ('Values','UTF-8 JSON with unique keys and depth at most 32 from root zero. Finite numeric magnitude may not exceed 9,007,199,254,740,991. Preserve numeric types and signed floating zero when reproducing checksums.'),
        ('Files','A .json extension selects document storage. Other names select SQLite. Use a trusted parent directory. SQLite sidecar preflight cannot prevent a local writer from changing the directory concurrently.'),
        ('Network','The editor binds to 127.0.0.1, normally port 7331. Requests check the local host and writes use browser session controls. Never expose it as a shared or public service.')])
    y=section(y,'Restore to a new path',
        'Stop writers. With the active workspace selected, create a complete export. Import to a new destination, verify it, compare summaries and inspect a known baseline before switching clients.')
    y=code(y,'./lattice export recovery.json','./lattice --db recovered.sqlite import recovery.json','./lattice --db recovered.sqlite verify')
    y=more(y,[('Operations','docs/operator.md'),('Runtime reproduction','runtime/README.md'),('Review record','audit/workbench/README.md')])
    end(y)
    c.save()


if __name__ == '__main__':
    fonts()
    overview()
    specification()
