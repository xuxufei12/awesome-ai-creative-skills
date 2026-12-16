"""Bilingual GitHub landing pages. All card destinations come from the catalogue."""
from collections import defaultdict
from html import escape
import re

EDITION = '2026-12-16-creative-3d-video'
GROUPS = [
    ('A', '从一处真实地点开始', 'Build a place', 'city'),
    ('B', '把照片和草图做成模型', 'Model from pictures and sketches', None),
    ('C', '给模型布光，安排镜头', 'Light and render a scene', 'light'),
    ('D', '让平面设计动起来', 'Animate a design', 'poster'),
    ('E', '把脚本和素材剪成短片', 'Direct a short film', 'short'),
    ('F', '按画面查找灵感', 'Find more references', None),
]
# Pairs with matching aspect ratios keep image edges aligned without CSS or cropping.
CLASSICS = [
    ('music-mv-lab', 0), ('knowledge-and-play', 0),
    ('animation', 0), ('code-video-lab', 0),
    ('worlds', 7), ('animation', 6),
]


def a(url, label):
    return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'


def text_pair(title, zh):
    return title.split(' / ', 1)[0 if zh else -1]


def table(cells):
    assert len(cells) % 2 == 0
    rows = []
    for pos in range(0, len(cells), 2):
        pair = cells[pos:pos + 2]
        row = ''.join(f'<td width="50%" align="center" valign="top">{cell}</td>\n' for cell in pair)
        rows.append('<tr>\n' + row + '</tr>\n')
    return '<table>\n' + ''.join(rows) + '</table>\n\n'


def project_page(r, skills, prompts, cases, sources, preview):
    """A compact project entry with methods and demos above provenance."""
    text = f"# {r['title']}\n\n{r['summary']}\n\n"
    text += (f"[{r['repo']}]({r['url']}) · [Example / 示例入口]({r['example_entry']}) · "
             f"[December picks](../docs/new-{EDITION}.md) · [本期专题](../docs/new-{EDITION}.zh-CN.md)\n\n")
    if r['preview_assets']:
        text += '## Effects / 效果展示\n\n' + preview(r['preview_assets'][:2]) + '\n'
        for item in r['preview_assets'][2:]:
            text += f"- [{item['label']}]({item['url']})\n"
        text += '\n'
    if skills:
        text += '<a id="skills"></a>\n\n## Skills\n\n'
        for s in skills:
            text += f"- [{s['name']}](../skills/{s['id']}.md) · [SKILL.md]({s['sources'][0]['url']})"
            if len(skills) > 1:
                text += ' — ' + s['description']
            text += '\n'
        text += '\n'
    for folder, title, rows in [('prompts', 'Prompts / 提示词', prompts), ('cases', 'Films / 案例', cases)]:
        if rows:
            text += f'## {title}\n\n'
            for row in rows:
                text += f"- [{row['title']}](../{folder}/{row['id']}.md)\n"
            text += '\n'
    text += f"## Setup / 制作环境\n\n{r['requirements']}\n\n{r['limits']}\n\n"
    text += '<details>\n<summary>Sources, version and licence / 来源、版本与许可</summary>\n\n'
    text += '| Field / 字段 | Source details / 来源信息 |\n|---|---|\n'
    for label, field in [('Category / 分类', 'category'), ('Type / 类型', 'type'),
                         ('Tools / 工具', 'hosts'), ('Stars', 'stars'), ('Checked / 核对时间', 'checked_at'),
                         ('Commit / 提交', 'commit'), ('Licence / 授权', 'license')]:
        value = ', '.join(r[field]) if field == 'hosts' else r[field]
        text += f'| {label} | {value} |\n'
    text += '\n' + sources(r['sources']) + '\n\n</details>\n\n'
    text += f"[Star history / Star 趋势](https://www.star-history.com/#{r['repo']}&Date)\n"
    return text


def publish(data, gallery, effect_record, effect_table, featured_update, categories, visual, write):
    projects = data['projects']
    skills = data['skills']
    prompts = data['prompts']
    topics = {g['slug']: g for g in gallery}
    issue = next(g for g in gallery if g.get('edition') == EDITION)
    batch = [r for r in projects if r.get('edition') == EDITION]
    clips = [c for c in data['cases'] if c.get('edition') == EDITION]
    recipes = [t for t in data['templates'] if t.get('edition') == EDITION]
    per_repo = defaultdict(list)
    for skill in skills:
        per_repo[skill['repo']].append(skill)
    examples = defaultdict(list)
    for prompt in prompts:
        if prompt.get('edition') == EDITION:
            examples[prompt['repo']].append(prompt)
    total = sum(len(g[3]) for g in visual)
    repo = data['repository']
    for zh in (True, False):
        suffix = '.zh-CN.md' if zh else '.md'
        other = '.md' if zh else '.zh-CN.md'
        home = 'README' + suffix
        latest = 'docs/new-' + EDITION + suffix
        archive = 'gallery/featured' + suffix
        field = 'title_zh' if zh else 'title_en'

        def tr(cn, en):
            return cn if zh else en

        def card(item, prefix=''):
            r, p, media, target, source, watch = effect_record(item)
            label = item[field]
            short = {'像素人物演绎整首歌曲': '像素故事 MV', '落珠如何堆出运气的形状': '落珠与概率'}
            label = short.get(label, label)
            via = []
            pid = item.get('prompt_id')
            if pid:
                via.append(a(prefix + f'prompts/{pid}.md', tr('提示词', 'Prompt')))
            if r and not p:
                ss = per_repo[r['repo']]
                if ss:
                    if len(ss) == 1:
                        via.append(a(prefix + 'skills/' + ss[0]['id'] + '.md', 'Skill'))
                    else:
                        via.append(a(prefix + target + ('#skills' if r.get('edition') == EDITION else ''), tr('技能包', 'Skills')))
                if r.get('scene_source'):
                    via.append(a(r['scene_source'], tr('源码', 'Code')))
            if watch:
                live = r and (r.get('experience_type') == 'page' or r.get('collection_kind') == 'H')
                via.append(a(watch, tr('体验', 'Explore') if live else tr('▶ 视频', '▶ Film')))
            if not via:
                via.append(a(prefix + target, tr('制作方法', 'Workflow')))
            img = (f'<a href="{prefix + target}"><img src="{escape(media, quote=True)}" '
                   f'alt="{escape(label, quote=True)}" width="460" loading="lazy"></a>')
            return img + '<br><b>' + a(prefix + target, label) + '</b><br><sub>' + ' · '.join(via) + '</sub>'

        def top(path):
            return (f'[{tr("首页", "Home")}](../{home})　/　'
                    f'[{tr("全部专题", "All features")}](../{archive})　/　'
                    f'[{tr("English", "简体中文")}]({path.rsplit(suffix, 1)[0] + other})\n\n')

        def credit():
            return ('<sub>Edinburgh Through the Lens · ' +
                    a('https://github.com/w1379/Edinburgh-Through-the-Lens', 'w1379') +
                    ' · ' + a('https://creativecommons.org/licenses/by/4.0/', 'CC BY 4.0') +
                    ' · ' + tr('原图', 'Original image') + '</sub>\n\n')

        text = '![awesome-ai-creative-skills — Curated skills & prompts for AI image and video generation](assets/banner.png)\n\n'
        nav = [('README' + other, tr('English', '简体中文')), (latest, tr('最新', 'New')),
               (archive, tr('专题', 'Features')), ('gallery/README.md', tr('画廊', 'Gallery')),
               ('catalog/README.md', tr('目录', 'Index'))]
        text += '<p align="center">' + ' · '.join(a(k, v) for k, v in nav) + '</p>\n\n'
        intro = tr('收录用 AI 做图片、三维场景和短片的方法。点开作品，就能找到对应的 Skill、提示词或源码。',
                   'Discover AI art, 3D scenes and short films. Open a work to find its Skill, prompt or code.')
        text += f'<p align="center">{intro}</p>\n\n'
        numbers = [('catalog/README.md', len(projects), tr('项目', 'projects')),
                   ('catalog/skills/README.md', len(skills), 'Skills'),
                   ('catalog/prompts/README.md', len(prompts), tr('提示词', 'prompts')),
                   ('catalog/cases/README.md', len(data['cases']), tr('案例', 'cases'))]
        text += '<p align="center"><sub>' + ' · '.join(a(path, f'{n:,} {label}') for path, n, label in numbers) + '</sub></p>\n\n'
        text += '<a id="astra-studio"></a>\n\n## ' + tr('12 月精选 · 从草图到银幕', 'December highlights') + '\n\n'
        text += table([card(c) for c in issue['items'][:6]])
        jumps = [(latest, tr('GPT-6.3 专题', 'GPT-6.3 picks')), (latest + '#edinburgh', tr('爱丁堡短片', 'Edinburgh')),
                 (latest + '#projects', tr(f'{len(batch)} 个新项目', f'{len(batch)} projects'))]
        text += '<p align="center">' + ' · '.join(a(k, v) for k, v in jumps) + '</p>\n\n'
        text += '<a id="find-tools"></a>\n\n## ' + tr('想做什么？', 'What would you like to make?') + '\n\n'
        paths = [
            ('三维', '3D', [('blender', 'Blender', 'Blender'), ('web-3d', '网页 3D', 'Web 3D'), ('simulation', '实景与仿真', 'Splats & simulation')]),
            ('设计', 'Design', [('image-generation', '图像生成', 'Images'), ('stickers', '表情包', 'Stickers'), ('game-assets', '像素', 'Pixel art')]),
            ('视频', 'Video', [('video-frameworks', '代码视频', 'Code video'), ('motion-graphics', '动效', 'Motion'), ('product-videos', '广告', 'Products'), ('editing', '剪辑', 'Editing')]),
            ('叙事', 'Stories', [('storytelling', '动画与 MV', 'Animation & MV'), ('education', '科普', 'Explainers'), ('biography-history', '传记', 'Biography'), ('interactive-html', '互动', 'Interactive')]),
            ('方法', 'Methods', [('directing', '导演提示词', 'Direction'), ('comfyui', 'ComfyUI', 'ComfyUI'), ('collections', '作品合集', 'Collections')]),
        ]
        assert {x[0] for _, _, group in paths for x in group} == {row[1] for row in categories}
        text += '<table width="100%">\n'
        for cn, en, group in paths:
            links = ' · '.join(a(f'catalog/{s}.md', tr(z, e)) for s,z,e in group)
            text += f'<tr><td width="18%"><b>{tr(cn,en)}</b></td><td width="760">{links}</td></tr>\n'
        text += '</table>\n\n'
        text += tr(f'[试试 5 份提示词模板]({latest}#templates) · [更多工作流](catalog/guides.md)',
                   f'[Try five prompts]({latest}#templates) · [More workflows](catalog/guides.md)') + '\n\n'
        text += '## ' + tr('灵感画廊', 'Inspiration gallery') + '\n\n'
        text += table([card(topics[key]['items'][pos]) for key,pos in CLASSICS])
        text += tr(f'[{total:,} 个预览 →](gallery/README.md) · [历期精选]({archive}) · [影片风格](gallery/custom-styles{suffix})',
                   f'[Browse {total:,} previews →](gallery/README.md)　 · 　[All features]({archive})　 · 　[Custom film styles](gallery/custom-styles{suffix})') + '\n\n'
        text += '<details>\n<summary>' + tr('按主题翻阅往期作品', 'Browse past collections by topic') + '</summary>\n\n'
        for g in gallery:
            if g == issue:
                continue
            text += f'<a id="{g["slug"]}"></a> ' + a('gallery/' + g['slug'] + suffix, g[field]) + '<br>\n'
        text += '<a id="custom-styles"></a> ' + a('gallery/custom-styles' + suffix, 'Lemo-Opuscar') + '\n\n</details>\n\n'
        text += '## ' + tr('Star 趋势', 'Star history') + '\n\n'
        text += f'[![Star History Chart](https://api.star-history.com/svg?repos={repo}&type=Date)](https://www.star-history.com/#{repo}&Date)\n\n'
        bottom = [('CONTRIBUTING.md', '参与贡献', 'Contribute'), ('docs/METHODOLOGY.md', '收录方法', 'Method'),
                  ('THIRD_PARTY_NOTICES.md', '来源与许可', 'Credits'), ('data/catalog.json', '数据', 'Data'),
                  ('docs/VALIDATION.md', '检查报告', 'Validation')]
        text += '<p align="center">' + '　·　'.join(a(f, tr(z, e)) for f,z,e in bottom) + '</p>\n'
        write(home, text)

        # Keep the original topic selectors and the complete gallery on small, separate pages.
        index = top('featured' + suffix) + '# ' + tr('精选专题', 'Featured collections') + '\n\n'
        index += tr('每个专题保留整组示例，点图打开对应的做法。', 'Open a collection, then follow any image to its workflow.') + '\n\n'
        index += tr('| 专题 | 作品 | 资料 |', '| Collection | Works | Reading |') + '\n|---|---:|---|\n'
        for g in gallery:
            path = g['slug'] + suffix
            more = ''
            if g.get('edition'):
                file = latest if g == issue else 'docs/new-' + g['edition'] + '.md'
                more = f'[{tr("项目清单","Project list")}](../{file})'
            index += f'| [{g[field]}]({path}) | {len(g["items"])} | {more} |\n'
            page = top(path) + '# ' + g[field] + '\n\n' + (more + '\n\n' if more else '')
            if g == issue:
                page += table([card(c, '../') for c in g['items']]) + credit()
            else:
                page += effect_table(g['items'], zh, '../')
            page += f'[{tr("查看其他专题", "Other collections")} →](featured{suffix})\n'
            write('gallery/' + path, page)
        index += f'| [Lemo-Opuscar · {tr("自定义影片风格","Custom styles")}](custom-styles{suffix}) | 10 | [Workflow](../docs/updates/lemo-opuscar-20261022.md) |\n\n'
        index += tr('更多工具 · [Ideoy](https://ideoy.ai) 用自拍制作竖屏表情短片，部分功能付费。',
                    'More tools · [Ideoy](https://ideoy.ai) turns a selfie into a vertical meme clip. Some features are paid.') + '\n'
        write(archive, index)
        custom = re.sub(r'\]\((?=(?:docs|prompts)/)', '](../', featured_update(zh))
        custom = custom.replace('href="prompts/', 'href="../prompts/')
        write('gallery/custom-styles' + suffix, top('custom-styles' + suffix) + custom.replace('## ', '# ', 1))

        # One named, bilingual edition with links to the actual source records.
        page = top(latest.split('/')[-1]) + '# ' + tr('从草图到银幕', 'From sketch to screen') + '\n\n'
        page += tr('**2026 年 12 月 · GPT-6.3 Astra、Claude Code 与更多创作工具**',
                   '**December 2026 · GPT-6.3 Astra, Claude Code and more**') + '\n\n'
        page += tr('[项目与 Skill](#projects)　 · 　[提示词模板](#templates)　 · 　[看视频](#watch)',
                   '[Projects and Skills](#projects)　 · 　[Starter prompts](#templates)　 · 　[Watch films](#watch)') + '\n\n'
        page += table([card(c, '../') for c in issue['items'][6:10]])
        page += '<a id="edinburgh"></a>\n\n### ' + tr('从爱丁堡的一张街景开始', 'Start with an Edinburgh street view') + '\n\n'
        first = next(r for r in batch if r['repo'].startswith('w1379/'))
        original = examples[first['repo']][0]
        page += tr('站在韦弗利桥上，照片只告诉你前方有什么。要拍出转过街角的镜头，还得把画面之外的坡道、屋顶和商铺接起来。作者在 Codex 中用 GPT-6.3 Astra 写 Blender 脚本，让整组镜头共用一座街区。',
                   'A bridge photo gives you one view. To take a camera around the corner, the artist had to extend the roofs, shopfronts and sloping streets beyond the frame. GPT-6.3 Astra in Codex wrote Blender scripts for a connected set.') + '\n\n'
        page += f'[{tr("看 44 秒短片","Watch the 44-second film")}]({first["experience_url"]}) · [{tr("读完整提示词","Full prompt")}]({original["sources"][0]["url"]}) · [{tr("看机位脚本","Camera script")}]({first["example_entry"]})\n\n' + credit()
        page += '<a id="projects"></a>\n\n## ' + tr('项目与 Skill', 'Projects and Skills') + '\n\n'
        page += tr('点标题看作品和依赖。「提示词」提供作者原句或节选，来源链接可查看完整上下文。日期为上游推送日。',
                   'Open a project for its examples and setup. Prompt links show the original wording or an excerpt with its source. Dates are upstream pushes.') + '\n\n'
        for token, cn, en, template in GROUPS:
            page += '### ' + tr(cn, en) + '\n\n'
            page += tr('| 想做的效果 | 直接打开 | 更新 |', '| Result | Open | Updated |') + '\n|---|---|---|\n'
            for r in (r for r in batch if r['collection_kind'] == token):
                name = r['repo']
                project = f'../projects/{r["id"]}.md'
                links = []
                if r.get('experience_url'):
                    kind = tr('体验','Explore') if r.get('experience_type') == 'page' else tr('▶ 视频','▶ Film')
                    links.append(f'[{kind}]({r["experience_url"]})')
                ss = per_repo[name]
                if len(ss) == 1:
                    links.append(f'[Skill](../skills/{ss[0]["id"]}.md)')
                elif ss:
                    links.append(f'[{len(ss)} Skills]({project}#skills)')
                if examples[name] and token != 'F':
                    links.append(f'[{tr("提示词","Prompt")}](../prompts/{examples[name][0]["id"]}.md)')
                if r['example_entry'] not in [s['sources'][0]['url'] for s in ss]:
                    links.append(f'[{tr("源码","Code") if r.get("scene_source") else tr("参考","Guide")}]({r["example_entry"]})')
                page += f'| [{text_pair(r["title"],zh)}]({project}) | {" · ".join(links)} | {r["upstream_pushed_at"][5:10]} |\n'
            page += '\n'
            if template:
                page += f'[{tr("试试这组提示词","Try a starter prompt")} →](../templates/studio-{template}.md)\n\n'
        page += '<a id="templates"></a>\n\n## ' + tr('换成自己的题材', 'Make it your own') + '\n\n'
        page += tr('以下是本仓库编写的双语模板。展开后替换【】里的内容即可。', 'Original bilingual templates for this collection. Expand a prompt and replace the bracketed inputs.') + '\n\n'
        for t in recipes:
            label = text_pair(t['title'], zh)
            body = t['text'].split('\n\n')[0 if zh else 1]
            page += f'<details>\n<summary>{escape(label)}</summary>\n\n' + '\x60\x60\x60text\n' + body + '\n\x60\x60\x60\n\n'
            page += f'[{tr("双语版与参考项目","Both languages and related projects")}](../templates/{t["id"]}.md)\n\n</details>\n\n'
        page += '<a id="watch"></a>\n\n## ' + tr('十个 Astra 镜头练习', 'Ten Astra film studies') + '\n\n'
        cells = []
        for c in clips:
            label = text_pair(c['title'], zh)
            cover, film = c['preview_assets']
            target = '../cases/' + c['id'] + '.md'
            via = [a(film['url'], tr('▶ 视频','▶ Watch')), a(c['source'], c['author'])]
            if c['prompt_id']:
                via.append(a('../prompts/' + c['prompt_id'] + '.md', tr('提示词','Prompt')))
            img = f'<a href="{escape(film["url"])}"><img src="{escape(cover["url"])}" width="440" alt="{escape(label)}"></a>'
            cells.append(img + '<br><b>' + a(target, label) + '</b><br><sub>' + ' · '.join(via) + '</sub>')
        page += table(cells)
        page += tr('作品与输入片段经 [Flowith](../projects/flowith-ai--awesome-gpt-6.3-astra.md) 索引。点作者名查看原帖。模型信息来自上游，收录时检查了文件和媒体链接，未逐个运行。','Works and prompt excerpts indexed via [Flowith](../projects/flowith-ai--awesome-gpt-6.3-astra.md). Follow each creator for the original post. Model labels come from the sources. Checks cover files and media links, without reproducing the projects.') + '\n\n'
        page += f'[{tr("核对记录","Source checks")}](../data/updates/{EDITION}.json) · [{tr("更多精选作品","More featured works")}](../{archive})\n'
        write(latest, page)
