"""Recreate the editable Bihar scenario workbook. pip install XlsxWriter"""
from pathlib import Path
import xlsxwriter as xw
out=Path(__file__).resolve().parents[2]/'web/cases/assets/Bihar-2030.xlsx'
wb=xw.Workbook(out)
wb.set_properties(dict(title="Bihar tourism • 2030 scenario",author="Portfolio case study"))
sh=wb.add_worksheet("Scenario")
s=wb.add_worksheet("Sensitivity")
brown='#552318'
cream='#FCF1DC'
def fmt(**extra):
    return wb.add_format(dict(font_name="Calibri",font_size=11,valign="vcenter",font_color="#30211A")|extra)
head=fmt(bg_color=brown,font_color='white',bold=True)
title=fmt(bg_color=brown,font_color='white',font_size=18,bold=True)
sub=fmt(bg_color=cream,font_color=brown,bold=True)
note=fmt(text_wrap=True)
for tab,cols,name in [(sh,[22,20,18,19,19,19],"Bihar tourism   /   2030 spending scenario"),(s,[23,19,19,19,19,19],"Sensitivity   /   2030 visitor spending")]:
    tab.hide_gridlines(2);tab.set_default_row(23);tab.set_row(0,37);tab.set_landscape()
    tab.fit_to_pages(1,1)
    for j,width in enumerate(cols): tab.set_column(j,j,width)
    tab.merge_range("A1:F1",name,title)
    tab.set_footer("&LBusiness Wars 4.0    /    Team CaseT    /    Portfolio reconstruction&R&P")
    tab.set_tab_color(brown)
def metric(pattern,inp=False):
    return fmt(num_format=pattern,bg_color="#E6F1FF" if inp else "#F8F7F3",font_color="#144CA3" if inp else "#252822",bold=inp)
num=metric('#,##0;[Red](#,##0);0')
pct=metric('0.0%')
sh.merge_range("A2:F2","Edit the blue inputs. All monetary values are in ₹ crore. Scenarios are illustrative.",sub)
for i,(label,val,lo,hi,desc) in enumerate([
    ('Investment',5500,5000,6000,'Total proposed budget range of ₹5,000–6,000 crore.'),
    ('Visit growth',.28,.05,.4,'Yearly growth in visits. Select 5% to 40%.'),
    ('Spend uplift',.2,0,.3,'Total increase per visit by 2030. Select 0% to 30%.'),
    ('Reference growth',.08,0,.4,'Yearly growth for comparison. No change in spend per visit.')],start=3):
    sh.write(i-1,0,label,note)
    sh.write(i-1,1,val,metric('#,##0' if i==3 else '0.0%',True))
    sh.data_validation('B'+str(i),dict(validate='decimal',criteria='between',minimum=lo,maximum=hi,ignore_blank=False,error_title='Outside range',error_message=desc))
    sh.merge_range(i-1,2,i-1,5,desc,note)
sh.freeze_panes(8,1)
sh.write_row("A8",["Year","Scenario","Case target","Reference","Gap vs ref.","Gap vs target"],head)
targets=[2000,3000,4500,6000,8000,10000]
m=lambda t,g=.28,u=.2: 2000*(1+g)**t*(1+u*t/5)
for t,target in enumerate(targets):
    i=9+t
    sh.write(f'A{i}',2025+t)
    sh.write(f'C{i}',target,num)
    sh.write_formula(f'B{i}',f'=$C$9*(1+$B$4)^(A{i}-$A$9)*(1+$B$5*(A{i}-$A$9)/5)',num,m(t))
    sh.write_formula(f'D{i}',f'=$C$9*(1+$B$6)^(A{i}-$A$9)',num,m(t,.08,0))
    sh.write_formula(f'E{i}',f'=B{i}-D{i}',num,m(t)-m(t,.08,0))
    sh.write_formula(f'F{i}',f'=B{i}-C{i}',num,m(t)-target)
gap=sum(m(i)-m(i,.08,0) for i in range(1,6))
for i,(label,f,style,v) in enumerate([
    ("Cumulative gap vs reference, 2026–30","=SUM(E10:E14)",num,gap),
    ("Gross spending gap / investment","=IF(B3>0,E16/B3,0)",metric('0.00"x"'),gap/5500),
    ("Growth needed for 2030 target","=(C14/C9/(1+B5))^(1/5)-1",pct,(5/1.2)**.2-1)],start=16):
    sh.merge_range(f'A{i}:D{i}',label,sub)
    sh.write_formula(f'E{i}',f,style,v)
sh.merge_range('A20:F20','The spending gap measures a scenario difference. It cannot establish causation, tax receipts or profit.',note)
chart=wb.add_chart({'type':'line'})
for c,color in [('B','#A13C1C'),('C','#236B61'),('D','#61768D')]:
    chart.add_series(dict(name=f'=Scenario!${c}$8',categories='=Scenario!$A$9:$A$14',values=f'=Scenario!${c}$9:${c}$14',line={'color':color,'width':2.5},marker={'type':'circle','size':5}))
chart.set_title({'name':'Annual gross visitor spending (₹ crore)'})
chart.set_y_axis({'min':0,'num_format':'#,##0'})
chart.set_legend({'position':'bottom'})
chart.set_size(dict(width=750,height=275))
sh.insert_chart('A22',chart)
s.merge_range("A2:F2","Read across for total spend uplift. Each row assumes a different annual growth rate in visits.",sub)
s.write('A4','Growth / uplift',head)
for j,u in enumerate([0,.1,.15,.2,.3],start=1):
    s.write(3,j,u,pct)
    for i,g in enumerate([.1,.15,.2,.25,.28,.3,.35,.4],start=5):
        s.write(f'A{i}',g,pct)
        s.write_formula(i-1,j,f'=Scenario!$C$9*(1+$A{i})^5*(1+{chr(65+j)}$4)',num,m(5,g,u))
s.conditional_format("B5:F12",dict(type="cell",criteria=">=",value=10000,format=fmt(bg_color="#D4ECDC",font_color="#155638")))
s.merge_range("A14:F14","Green cells reach the original 2030 target of ₹10,000 crore.",sub)
for i,txt in enumerate([
    'Team CaseT proposed the investment range and 2025–30 revenue path for Business Wars 4.0 at IIM Bodh Gaya.',
    'This reconstruction treats the path as nominal gross visitor spending. The growth assumptions and comparison are new.',
    'The model compounds visits annually and phases in the increase in spend per visit in five equal steps.',
    'The budget affects only the comparison ratio. Visitor growth is an independent assumption.',
    'The workbook omits operating margins, taxes, discounting, financing and displacement. It cannot determine financial returns.'],start=16):
    s.merge_range(f'A{i}:F{i}',txt,note);s.set_row(i-1,33)
wb.close()
