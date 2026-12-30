from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from pathlib import Path
import pandas as pd
import numpy as np
root=Path('document')
stats=pd.read_csv('results/summary.csv')
trials=pd.read_csv('results/trials.csv')
core=stats[stats.suite=='Core']
back=pd.read_csv('results/backbones.csv')
title='BlindSpot: Budget-Constrained Active Provenance Discovery for Correlated Failure Recovery in Multi-Agent LLM Systems'
refs=[
'M. Cemri et al., “Why Do Multi-Agent LLM Systems Fail?” 2025. https://arxiv.org/abs/2503.13657',
'J. Gao et al., “Copies or Sources? Measuring How LLM Aggregators Count Restated Evidence in Multi-Agent Systems,” 2026. https://arxiv.org/abs/2610.06192',
'A. Pandey et al., “Certified Multi-Source Integrity for Structured Agent Actions,” Proceedings of the Fourth UK AI Conference, PMLR 348, pp. 134–147, 2026. https://proceedings.mlr.press/v348/pandey26a.html',
'“Choosing the Second Check: Provenance-Guided Verification for AI Agents,” indexed abstract, December 2026. Primary publication details unconfirmed. https://arcxiv.org/abs/2612.13974',
'Sajib-006, SilentGuard, software and evaluation harness. https://github.com/Sajib-006/silentguard',
'Sajib-006, AgentOrchBench, count split, CC BY 4.0. https://huggingface.co/datasets/Sajib-006/AgentOrchBench',
'Y. Tian, Z. Shi and B. Zhao, “Beyond Function Calling: Benchmarking Tool-Using Agents under Tool-Environment Unreliability,” 2026. https://arxiv.org/abs/2606.25819',
'Foreverskyou, ToolBench-X, task archive. https://huggingface.co/datasets/Foreverskyou/ToolBench-X',
'X. L. Dong, L. Berti-Équille and D. Srivastava, “Integrating Conflicting Data: The Role of Source Dependence,” VLDB, 2009. https://www.lunadong.com/publication/dependence_vldb.pdf',
'D. J. Lizotte, O. Madani and R. Greiner, “Budgeted Learning of Naïve-Bayes Classifiers,” UAI, 2003. https://www.omadani.net/pubs/2003before/Budget-NB_uai03.pdf',
'Hugging Face, SmolLM2-135M-Instruct, quantized ONNX. https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct',
'ONNX Community, Qwen2.5-0.5B-Instruct, quantized ONNX. https://huggingface.co/onnx-community/Qwen2.5-0.5B-Instruct']
def xml(tag,**attrs):
    x=OxmlElement('w:'+tag)
    for k,v in attrs.items():x.set(qn('w:'+k),str(v))
    return x
def start(compact=False):
    global d, paper, width, num
    paper=compact
    num=0
    d=Document()
    d.core_properties.title=title
    d.core_properties.author='BlindSpot AI research project'
    sec=d.sections[0]
    sec.page_width=Inches(8.5)
    sec.page_height=Inches(11 if paper else 11.7)
    sec.left_margin=sec.right_margin=Inches(.7 if paper else .85)
    sec.top_margin=sec.bottom_margin=Inches(.78)
    width=3.36 if paper else 6.75
    for tag,size in [('Normal',10 if paper else 11),('Heading 1',11 if paper else 23),('Heading 2',10 if paper else 14),('Caption',8 if paper else 9)]:
        st=d.styles[tag]
        st.font.name='Times New Roman' if paper else 'Calibri'
        st.font.size=Pt(size)
        st.font.color.rgb=RGBColor.from_string('171717' if paper else ('087868' if tag=='Heading 2' else '192E49'))
        st.paragraph_format.space_after=Pt(3 if paper else 7)
        st.paragraph_format.space_before=Pt(6 if tag.startswith('Heading') else 0)
        st.paragraph_format.line_spacing=1 if paper else 1.1
    hdr=sec.header.paragraphs[0]
    r=hdr.add_run('BLINDSPOT AI      /      '+('RESEARCH MANUSCRIPT' if paper else 'COMPUTER SCIENCE    •    PROJECT REPORT'))
    r.font.size=Pt(8)
    r.font.color.rgb=RGBColor.from_string('087868')
    foot=sec.footer.paragraphs[0]
    foot.alignment=Align.RIGHT
    foot.add_run('December 2026     /     ').font.size=Pt(8)
    foot._p.append(xml('fldSimple',instr='PAGE'))
    return d
def para(s):
    p=d.add_paragraph(s)
    if paper:p.alignment=Align.JUSTIFY
    return p
def h(s):
    p=d.add_heading(s,1)
    if paper:p.alignment=Align.CENTER
    else:p.paragraph_format.page_break_before=True
def sub(s):d.add_heading(s,2)
def pic(name,cap):
    global num
    num+=1
    p=d.add_paragraph()
    p.paragraph_format.keep_with_next=True
    p.alignment=Align.CENTER
    p.add_run().add_picture(str(root/'figures'/(name+'.png')) if '.' not in name else name,width=Inches(width))
    d.add_paragraph(f'Fig. {num}. '+cap,'Caption')
def table(headers,rows):
    t=d.add_table(rows=0,cols=len(headers))
    t.autofit=False
    for col in t.columns:col.width=Inches(width/len(headers))
    for i,row in enumerate([headers]+list(rows)):
        tr=t.add_row()
        tr._tr.get_or_add_trPr().append(xml('cantSplit'))
        if i==0:tr._tr.get_or_add_trPr().append(xml('tblHeader'))
        for cell,v in zip(tr.cells,row):
            cell._tc.get_or_add_tcPr().append(xml('shd',fill=('203654' if not paper else '383838') if not i else ('EBF1F6' if i%2 else 'F7F9FD')))
            p=cell.paragraphs[0]
            p.paragraph_format.space_before=Pt(2 if paper else 4)
            p.paragraph_format.space_after=Pt(2 if paper else 4)
            r=p.add_run(str(v))
            r.bold=not i
            r.font.size=Pt(8 if paper else 9.5)
            if not i:r.font.color.rgb=RGBColor.from_string('FFFFFF')
def code(text):
    p=d.add_paragraph()
    r=p.add_run(text)
    r.font.name='Consolas'
    r.font.size=Pt(8 if paper else 10)
    p._p.get_or_add_pPr().append(xml('shd',fill='EFF4F8'))
def cite():
    for i,r in enumerate(refs):
        p=para(f'[{i+1}] '+r)
        p.alignment=Align.LEFT
        p.runs[0].font.size=Pt(8 if paper else 10)
def save(file):d.save(root/file)
def percent(x):return f'{x:.1%}'
def results():
    table(['Policy','Acc.','Cover','Cost'],[(r.method,percent(r.accuracy),percent(r.coverage),f'{r.cost:.2f}') for r in core.itertuples()])
def bootstrap():
    g=trials[trials.suite=='Core'].groupby(['seed','method']).correct.mean().unstack()
    lo,hi=np.percentile(np.random.default_rng(7).choice(g.BCAPD-g.Static,(10000,len(g))).mean(axis=1),[2.5,97.5])
    return f'{100*lo:.2f} to {100*hi:+.2f}'
abstract='Four agreeing agents may depend on a single corrupted record. We study whether a verifier should spend scarce credits learning that relationship before requesting another reading. Budget-Constrained Active Provenance Discovery (BCAPD) compares four actions using a discounted binary evidence model and a one-step loss estimate. In 550 paired simulated cases it returned 391 correct decisions, made 28 errors and abstained 131 times. Majority voting was correct on 225 cases. A fixed lineage inquiry followed by independent verification reached 400 correct decisions at a lower mean cost. The adaptive method therefore improves on voting in this setting but does not establish an advantage over the simpler provenance policy. Two constrained local model tests and answer-level replays probe narrower parts of the pipeline.'
gap='The specific question is whether uncertain links should be purchased from the same finite allowance as new observations, consistency checks and selective retries. Its empirical test requires frozen outcomes, a static lineage-first policy and a version that cannot request links. We make no priority claim. A targeted review cannot establish that all previous work omitted this combination.'
math1='Let Y ∈ {0,1} denote the unknown option. Worker i reports xᵢ, reliability rᵢ, age tᵢ in hours, a version tag and possibly a root. With a uniform prior and symmetric conditionally independent errors, the likelihood ratio of a positive reading is qᵢ/(1−qᵢ). A negative reading inverts it. We shrink stale reliability toward chance using qᵢ = 0.5 + (rᵢ−0.5) exp(−tᵢ/60).'
math2='Let dᵢⱼ be estimated root overlap. Define mᵢ = 1 + Σⱼ≠ᵢ dᵢⱼ and z = Σᵢ (2xᵢ−1) log(qᵢ/(1−qᵢ))/mᵢ. Support for option 1 is p = 1/(1+exp(−z)). A cluster of k exact copies with equal reliability has mᵢ = k, so its total weight is one reading. Fractional weights give a composite likelihood approximation. They do not define a consistent joint posterior over graph partitions.'
math3='For criticality κ, a wrong decision costs κ and review costs 0.20. Accept the more likely option when κ min(p,1−p) ≤ 0.20. For acquisition use L(p) = min(0.20, κ min(p,1−p)) + 0.15κp(1−p). The second term is proportional to expected squared error for a Bernoulli forecast. It values information even when both possible outcomes leave the same terminal action.'
math4='For check quality q, the predicted probability of a positive reading is qp + (1−q)(1−p). Simulate both outcomes and recompute support. For tracing, compare the partition implied by tags against all-distinct roots. Weight the first case by the maximum estimated pair dependence and pool missing tags for this hypothesis. This is a coarse approximation to marginalizing over all possible source partitions.'
math5='Rank actions by S(a) = [L(p) + U(a) − Σᵥ P(v|a)L(pᵥ)] / C(a). Only tracing receives U = 0.60κ Σ dᵢⱼ(1−dᵢⱼ) / binom(n,2), summed over agreeing original pairs. This is the estimated quadratic uncertainty removed by a successful link query. It can overvalue tracing when the service is unavailable. All constants are design choices.'
pseudo="""Collect parallel readings and retain originals
Repeat
  estimate support and terminal option
  filter attempted or unaffordable actions
  score remaining pairs of outcomes
  if best score ≤ 0.0005 or none, stop
  charge chosen action even on failure
  update claims or reveal origin labels
Return option or abstain and record path"""
comparison='Out of 325 incorrect initial majorities, BCAPD recovered 168 and endorsed 28. It withheld the remaining 129. Two additional abstentions displaced correct majorities. Coverage was 419/550 and error conditional on answering was 28/419 (6.68%). A high conditional accuracy alone would conceal the cost of withholding a useful answer.'
significance='BCAPD alone was correct in 40 paired cases against Static, while Static alone was correct in 49. The two-sided exact sign test on those discordant pairs gives p = 0.397. Resampling the 50 seed blocks 10,000 times with generator seed 7 gives a percentile 95% interval of '+bootstrap()+' percentage points for the accuracy difference. These exploratory estimates do not establish superiority or equivalence.'
replay='AgentOrchBench supplied 36 count questions [6]. We retained 210 fault effects that changed the reference count. For ToolBench-X [7,8], 45 pipe-delimited answers qualified, including 28 parallel and 17 mixed cases. We kept the first field and replaced the suffix with “unavailable” to construct an alternative. No sequential case met the filter. The answer key determines the ordering of two options through the seeded generator. The policy observes only binary readings.'
limitations='Both replays force a shared error and reuse synthetic verifier outcomes. Replacing the answer strings while keeping the same binary labels would leave decisions unchanged. These scores measure the response to the imposed fault pattern. They cannot be reported as end-to-end benchmark performance, tool execution success or natural-language task understanding.'
models='Using local quantized ONNX models [11,12], we passed each of five initial readings through a prompt requesting the reported clearance digit. Decoding chose the larger of the two digit logits. Each model copied 40 of 50 digits correctly over ten hidden-source seeds. Both produced 8/10 correct BCAPD decisions and 4/10 with either majority or Static. These small paired runs test extraction under constrained decoding. They provide little evidence about open-ended reasoning.'
complexity='For n readings and A available checks, one support update costs O(n²). Each action considers two outcomes. At most A purchases occur because the attempted set grows monotonically, giving O(A²n²) worst-case scoring time and O(n² + A²) space including pair records and action scores. Here A ≤ 4. Full reachability from R roots adds O(R(V+E)) time for graph export.'
protocol='The study contains 1,205 matched cases and 15,665 policy evaluations. The main set crosses eleven scenarios with seeds 0–49. Each policy sees the same initial source state and pre-sampled action outcomes. The verification ceiling is eight credits except in the budget sweep. Initial reads differ for the single-worker control.'
metrics='Accuracy counts abstentions as misses. Coverage is the fraction answered. Conditional risk is the error rate among answers. Recovery and wrong acceptance use incorrect initial majorities as their denominator. Brier score averages (p−Y)². Majority uses its vote share as a probability proxy. Edge detection uses threshold 0.5 on original pairs after any successful trace.'
ablation='Removing retries increased accuracy to 74.00% but also increased wrong-majority acceptance from 8.62% to 11.38%. It cost 4.91 credits on average. Removing tracing reduced accuracy to 66.00%. These interventions affect which other actions remain affordable. The observed effects cannot be added together.'
transfer='The transfer suite uses three interleaved roots assigned by worker index modulo three. It combines first-root and last-root corruption at rate 0.65. Mean accuracy was 87.33% versus 66.67% for Static. The topology and fault rate changed together, so this result cannot isolate a topology effect. No learned model was fitted on this split.'
failure='In the multiple-fault case at seed 2, the correct option was 0. The trace and independent check left support for option 1 at 0.9978. A shared source and a second faulty path can agree even after the partition is known. High support is dangerous when nominal verifier reliability is wrong.'

