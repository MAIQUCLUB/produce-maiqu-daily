"""Build the 004-style five-story edition from researched input, not from news feeds."""
from pathlib import Path
import argparse
import html
import json
import math
import shutil
import yaml
from build_poster import validate, write_research_notes, visual_width

FONT = 'MiSans'
# The current soft-tech reference is a restrained mint-blue editorial palette.
# The palette is a layout default; a future issue may choose another palette via
# its design brief while keeping the same readability and spacing checks.
COLORS = {'paper':'#F6FCFA','header':'#DDF2EC','header2':'#C5E6DE',
          'ink':'#193D3D','indigo':'#1F5B5B','blue':'#2B8783','muted':'#648181',
          'line':'#C8DEDA','yellow':'#E9C96A','pale':'#E8F5F1','metric':'#DDEFE9','footer':'#E5F2EF'}

def fill(color):
    return {'type':'solid','color':color}

def rect(eid,box,color,rounded=False):
    item={'elementId':eid,'elementType':'shape','bounds':box,
          'shapeName':'roundRect' if rounded else 'rect','fill':fill(color)}
    if rounded: item['adjustments']=[8000]
    return item

def txt(eid,box,value,size,color='$ink',bold=False,align='left',wrap=False,lh=1.28):
    return {'elementId':eid,'elementType':'text','bounds':box,'content':{
        'text':value,'fontSize':size,'color':color,'fontFamily':FONT,'lineHeight':lh,
        'align':[align,'top'],'wrap':wrap,**({'bold':True} if bold else {})}}

def line(eid,x,y,width,color='$line'):
    return {'elementId':eid,'elementType':'line','bounds':[x,y,width,2],
            'viewBox':[width,2],'points':f'0,1 {width},1','curve':'sharp',
            'border':{'style':'solid','width':0.9,'color':color}}

def pic(eid,box,src,mode='contain'):
    return {'elementId':eid,'elementType':'image','bounds':box,'src':src,
            'fit':{'mode':mode},'cropShape':{'shapeName':'roundRect','adjustments':[5000]}}

def wrap_lines(value,width,size,measure):
    result=[]
    for para in value.split('\n'):
        current=''
        for char in para:
            if current and measure(current+char,size)>width:
                # Avoid beginning a line with closing punctuation.
                if char in '，。！？；：、）》】”’％%':
                    result.append(current+char);current=''
                else:
                    result.append(current);current=char
            else: current+=char
        if current: result.append(current)
    return result or ['']

def block(eid,x,y,width,value,size,measure,color='$ink',bold=False,lh=1.3,max_lines=None,highlight=None):
    rows=wrap_lines(value,width-6,size,measure)
    if max_lines and len(rows)>max_lines:
        raise ValueError(f'{eid} needs {len(rows)} lines (max {max_lines}); edit copy, do not shrink type')
    text=''.join('<p>'+html.escape(s)+'</p>' for s in rows)
    if highlight:
        text=text.replace(html.escape(highlight),f'<span style="color:$blue">{html.escape(highlight)}</span>')
    height=math.ceil(len(rows)*size*lh)+4
    return txt(eid,[x,y,width,height],text,size,color,bold,lh=lh),height

def takeaway(eid,x,y,width,item,size,measure):
    value=item['direction']+'｜'+item['takeaway']
    element,height=block(eid,x,y,width,value,size,measure,'$indigo',lh=1.3,max_lines=3)
    direction=html.escape(item['direction'])
    element['content']['text']=element['content']['text'].replace(direction,f'<span style="color:$blue"><strong>{direction}</strong></span>',1)
    return element,height

def copy_media(source,output,relative):
    path=(source/relative).resolve()
    if not path.is_file(): raise FileNotFoundError(path)
    dest=output/relative
    if Path(relative).is_absolute() or '..' in Path(relative).parts or not relative.startswith('media/'):
        raise ValueError('Images must use relative media/ paths')
    dest.parent.mkdir(parents=True,exist_ok=True)
    if path!=dest.resolve(): shutil.copy2(path,dest)

def build(data,output,source,font_path=None):
    count=validate(data)
    if count!=5 or data.get('layout')!='magazine-004':
        raise ValueError('magazine-004 requires exactly five researched stories')
    output.mkdir(parents=True,exist_ok=True)
    assets=Path(__file__).resolve().parent.parent/'assets'/'magazine-004'
    shutil.copytree(assets,output/'media',dirs_exist_ok=True)
    items=[item for group in data['groups'] for item in group['items']]
    for item in items:
        for key in ['org','status','headline','caption','image','image_url','image_page','image_note']:
            if not item.get(key): raise ValueError(f'Missing {item["title"]}.{key}')
        copy_media(source,output,item['image'])
    for key in ['date','date_range','verified_at','section','footer_note']:
        if not data.get(key): raise ValueError(f'Missing {key}')
    cache={}
    if not font_path:
        bundled_font=Path.home()/'.kimi-work'/'bin'/'kimi-tools'/'fonts'/'12-MiSans.ttf'
        if bundled_font.is_file(): font_path=bundled_font
    if font_path:
        from PIL import ImageFont
        def measure(s,size):
            if size not in cache: cache[size]=ImageFont.truetype(str(font_path),size)
            return cache[size].getlength(s)
    else:
        measure=visual_width
    e=[rect('header-bg',[0,0,1080,178],'$header'),
       {'elementId':'header-angle','elementType':'shape','bounds':[650,0,430,178],
        'shapeName':'custom','viewBox':[430,178],'path':'M0,0 L430,0 L430,178 L0,178 Z','fill':fill('$header2')},
       pic('header-illustration',[710,54,326,126],'media/header-software.png'),
       pic('brand-logo',[50,22,36,36],'media/brand-mark.png'),
       txt('brand-kicker',[100,25,170,24],'每日编辑部',16,'$indigo'),
       txt('date',[270,24,370,28],data['date'],18,bold=True),
       rect('issue-pill',[900,20,130,38],'$yellow',True),
       txt('issue',[900,27,130,24],f'第 {int(data["issue"]):03d} 期',18,bold=True,align='center'),
       txt('main-title',[50,62,620,66],data['title'],55,bold=True,lh=1.05),
       txt('subtitle',[52,136,395,24],f'5 条精选 · {data["subtitle"]}',16,'$indigo'),
       txt('range',[450,136,230,24],f'覆盖 {data["date_range"]}',15,'$indigo'),
       line('header-rule',50,169,590,'$indigo'),
       rect('section-bg',[50,190,980,48],'$pale'),rect('section-edge',[50,190,5,48],'$blue'),
       pic('section-icon',[66,199,30,30],'media/section-software.png'),
       txt('section-title',[110,198,760,32],data['section'],24,bold=True),
       txt('section-count',[884,202,120,24],'5 条',16,'$muted',align='right')]
    lead=items[0]
    e.extend([txt('lead-kicker',[50,250,420,24],data['lead_kicker'],15,'$blue',True),
              line('lead-kicker-rule',470,260,560),
              rect('lead-image-bg',[50,282,440,240],'$pale',True),
              pic('lead-image',[50,282,440,240],lead['image'],lead.get('image_fit','contain')),
              txt('lead-caption',[50,530,440,28],lead['caption'],13,'$muted'),
              rect('metric-bg',[50,566,440,112],'$metric',True),
              txt('metric-left',[68,578,195,43],lead['metric_left'],32,bold=True),
              txt('metric-right',[280,578,192,43],lead['metric_right'],32,bold=True),
              txt('metric-left-label',[70,624,190,22],lead['metric_left_label'],14,'$indigo'),
              txt('metric-right-label',[282,624,190,22],lead['metric_right_label'],14,'$indigo'),
              txt('metric-note',[70,651,402,22],lead['metric_note'],12,'$muted'),
              txt('lead-org',[530,282,500,28],lead['org']+' · '+lead['status'],16,'$indigo',True)])
    title,th=block('lead-headline',530,318,500,lead['headline'],38,measure,bold=True,lh=1.18,max_lines=2,highlight=lead.get('highlight'))
    by=318+th+12
    body,bh=block('lead-body',530,by,500,lead['body'],20,measure,max_lines=6,lh=1.32)
    # Keep a visible editorial pause between the lead facts and the takeaway.
    take_y=by+bh+22
    take,kh=takeaway('lead-takeaway',530,take_y,500,lead,19,measure)
    sy=max(650,take_y+kh+12)
    if sy+22>690: raise ValueError('Lead copy collides with bottom rule')
    e.extend([title,body,take,txt('lead-source',[530,sy,500,22],lead['source'],13,'$muted'),
              line('lead-rule',50,704,980),
              txt('notes-kicker',[50,722,300,24],'更多前沿 · 四篇短报道',15,'$blue',True),
              line('notes-kicker-rule',350,731,680)])
    log=[]
    y=748
    for idx,item in enumerate(items[1:],2):
        tx,ix=(330,50) if idx%2==0 else (50,780)
        title,th=block(f'story-{idx}-headline',tx,y+32,700,item['headline'],28,measure,bold=True,lh=1.16,max_lines=1,highlight=item.get('highlight'))
        by=y+32+th+9
        body,bh=block(f'story-{idx}-body',tx,by,700,item['body'],19,measure,max_lines=3,lh=1.3)
        ky=by+bh+8
        take,kh=takeaway(f'story-{idx}-takeaway',tx,ky,700,item,17,measure)
        sy=max(y+200,ky+kh+8)
        row_h=max(225,math.ceil(sy+22-y+3))
        if y+row_h>1650: raise ValueError(f'Story {idx} collides with footer; revise copy')
        e.extend([txt(f'story-{idx}-org',[tx,y,510,25],f'{idx:02d} / '+item['org'],16,'$indigo',True),
                  txt(f'story-{idx}-status',[tx+520,y+2,180,22],item['status'],12,'$muted',align='right'),
                  title,body,take,txt(f'story-{idx}-source',[tx,sy,700,22],item['source'],13,'$muted'),
                  rect(f'story-{idx}-img-bg',[ix,y+24,250,160],'$pale',True),
                  pic(f'story-{idx}-image',[ix,y+24,250,160],item['image'],item.get('image_fit','contain'))])
        caption,ch=block(f'story-{idx}-caption',ix,y+190,250,item['caption'],12,measure,color='$muted',lh=1.2,max_lines=2)
        e.append(caption)
        if idx<5:e.append(line(f'story-{idx}-rule',50,y+row_h-4,980))
        log.append({'story':idx,'y':y,'row_height':row_h,'body_lines':round((bh-4)/(19*1.3)), 'last_text_bottom':sy+22})
        y+=row_h
    e.extend([rect('footer-bg',[0,1660,1080,260],'$footer'),line('footer-rule',50,1660,980,'$indigo'),
              rect('footer-accent',[50,1660,80,3],'$yellow'),
              txt('footer-title',[50,1674,340,32],'我们怎么选资讯',21,bold=True),
              txt('footer-note',[50,1714,340,104],data['footer_note'],16,wrap=True,lh=1.36),
              txt('footer-verified',[50,1823,355,21],'核验至 '+data['verified_at'],12,'$muted'),
              line('footer-skill-accent',50,1852,42,'$yellow'),
              txt('footer-skill-title',[50,1862,330,22],'日报 Skill 已开源，可复用',15,bold=True),
              txt('footer-skill-link',[50,1886,470,22],'github.com/MAIQUCLUB/produce-maiqu-daily',14,'$blue'),
              rect('footer-divider',[410,1680,1,166],'$line'),
              txt('footer-community-title',[440,1674,450,32],'麦趣社大学生职业成长交流群',21,bold=True),
              txt('footer-community-body',[440,1714,400,120],'每天公益分享国内外科技前沿、招聘和行业动态，也推荐值得参加的竞赛、实践和实习机会。围绕技术、求职等大家关心的话题组织分享会和交流会。欢迎带着疑问来聊，一起想想下一步怎么走。',16,wrap=True,lh=1.36),
              txt('footer-next',[440,1840,380,24],'下一期 · '+data['next_label'],15,'$indigo',True),
              pic('footer-qr',[900,1672,118,118],'media/wechat-community-qr-small.png'),
              txt('footer-qr-caption',[864,1800,190,26],'微信扫码加入',15,'$blue',True,align='center')])
    for el in e:
        x,y,w,h=el['bounds']
        if min(x,y,w,h)<0 or x+w>1081 or y+h>1921: raise ValueError(f'Out of page: {el["elementId"]}')
    main={'version':'v2','title':f'麦趣社 · {data["date"]} {data["title"]}｜第 {int(data["issue"]):03d} 期',
          'size':[1080,1920],'customFonts':[{'family':FONT,'src':'https://statics.kimi.ai/neo-design-static/p-font/MiSans.ttf'}],
          'theme':{'colors':COLORS},'pages':['pages/daily.page']}
    (output/'pages').mkdir(exist_ok=True)
    (output/data['output_name']).write_text(yaml.safe_dump(main,allow_unicode=True,sort_keys=False,width=1200),encoding='utf-8')
    (output/'pages/daily.page').write_text(yaml.safe_dump({'pageType':'content','background':fill('$paper'),'elements':e},allow_unicode=True,sort_keys=False,width=1200),encoding='utf-8')
    write_research_notes(data,output)
    with (output/'研究底稿.md').open('a',encoding='utf-8') as f:
        f.write('\n## 配图与版式记录\n\n')
        for i,item in enumerate(items,1):
            f.write(f'### {i:02d} {item["org"]}\n\n- 图源页面：<{item["image_page"]}>\n- 图片／数据源：<{item["image_url"]}>\n- 图像处理与证据边界：{item["image_note"]}\n\n')
        style=data.get('visual_style') or {}
        style_name=style.get('name','当前版式参考') if isinstance(style,dict) else str(style)
        f.write(f'版式：{style_name}；1080×1920、MiSans、主打加四条短讯及双栏社群页脚。正文 20/19px，短讯标题 28px，主打 38px；内容过长时报错，不缩小字号。\n')
    (output/'input.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    (output/'layout-check.json').write_text(json.dumps(log,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Built 5 stories: {output/data["output_name"]}')
    print(json.dumps(log,ensure_ascii=False))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True);p.add_argument('--output',required=True);p.add_argument('--font')
    args=p.parse_args();inp=Path(args.input).resolve()
    build(json.loads(inp.read_text(encoding='utf-8')),Path(args.output).resolve(),inp.parent,args.font)
