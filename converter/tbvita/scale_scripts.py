"""Halves the pixel sizes in the decompiled scripts, as the Vita runs the game at
960x544 instead of 1920x1080. This must only be applied once to a file.
"""

import os, re, sys

ROOT = None

PIX = ['xminimum','yminimum','xmaximum','ymaximum','xoffset','yoffset',
       'eyes_size','child_size','xsize','ysize','xbase','xdrift','ydepth',
       'xspeed','yspeed','xpos','ypos','spacing','padding','xysize','offset',
       'width','height','size','xoff','pos','xpan','ypan','text_size']
NONPIX = ['zoom','alpha','align','xalign','yalign','xanchor','yanchor','anchor',
          'rotate','blur','ease','easein','easeout','linear','pause','repeat',
          'time','start','fast','count','value','range','text','delay','volume',
          'loop','fps','xfadein','xfadeout','crop','matrixcolor','warp','dissolve',
          'at','sound','channel','zorder','layer','tag','behind','truecenter']
STOPW = set(PIX) | set(NONPIX)

# defines/defaults/assignments whose bare value IS pixel
HALVE_SET = {
    'low_yoffset','olya_pos','dad_pos','mom_pos','bg_loop','lang_btn_ypos',
    'case_guard_jump_range','goosegame_xoffset','goosegame_yoffset',
    'goosegame_width','goosegame_height','goosegame_behind_bush',
    'gh_baseY','gh_raiseY','olya_y',
    # v2
    'xmid','xrmid','xfmid','pal_fg_width','d5_snow_polina_offset',
    'd5_snow_olya_offset','sect_spacing','goose_speed_lvl1','goose_speed_lvl2',
    'goose_speed_lvl3','case_clock_arrow_pos','olya_special_xoffset',
    'dx_bonus','bg_center','flowchart_selector_data','xpmid','xlmid',
    # v4 (also bare-assigned in init python)
    'goosegame_goosespeed',
}
# $ dollar-only names whose RHS is pixel (no define/default side effects)
DOLLAR_ONLY = {
    'x1','x2','x3','x4','x5','y1','y2','y3','y4','y5',
    'pref_b_x1','pref_b_y1','pref_b_x2','pref_b_y2',
    'stove_spd','stove_range','stove_offset','sett','photo',
    'target_pos','dpos_bg','dpos_beast','dpos_master','dpan',
    'dad_y','mom_y','oly_y','d5_drag_xstep','d5_cross_anton_xoffset',
}
PIXEL_DOLLAR = HALVE_SET | DOLLAR_ONLY | {'x','y','xpos','ypos','xoffset','yoffset'}
# bare (line-start, no $) python assignments whose RHS is pixel
BAREPIX = {
    'good_x','good_y','good_render','cur_x','cur_y','to_x','to_y',
    'goosegame_goosespeed','goosegame_goosesize',
    'camera_speed_nodes','clue_pos','clue_dist','gallery_slot_size',
    'eps','Width','Height','fix_hand_a_on_suefa',
    'wolf_xoffset','bear_xoffset','owl_xoffset','fox_xoffset',
    'slide_distance','rand_size','t_y',
    # v4 (img_backrounds_day_4 randint lines; numeric bare x=/y= verified zero elsewhere)
    'x','y',
}
# bare names needing allow_calls=True on RHS
CALLPIX = {'good_render'}
# savekatya tuning vars: pixel vs time (windel)/decay(decmod)/str(disp)
SKPIX_RE = re.compile(r'^SK_(?:spd|sps|boost|trigrange)_')
GUI_SUFFIX = ('xpos','ypos','xoffset','yoffset','width','height','spacing',
              'size','borders','xsize','ysize','offset')
# calls whose args are pixels (bypass call-skip in halve_nums)
PIXELCALLS = {'randint','y_val','yk_val','yamulet_val','ycross_val','int',
              'yp_val','yf_val','yfg_val','yfp_val','absolute',
              # v4: literal-pixel constructors (args otherwise call-skipped)
              'CookSettings','PhotoEngine'}
# aqkorm/walkaway kwargs that are pixel
AQQW = {'xbase','xoff','xdrift','ydepth','diff_x','diff_y','diffY'}

ANCH = re.compile(
    r'(?<![\w.])(?P<kw>' + '|'.join(sorted(PIX, key=len, reverse=True)) + r')\b'
    r'|(?<=\.)(?P<dot>width|height|pos|sect_size|xpos|ypos|xoffset|yoffset|xsize|ysize)(?=\s*=)'
    r'|(?P<adj>ui\.adjustment\s*\()'
    r'|(?P<gi>gui\.init\s*\()'
    r'|(?P<cf>config\.screen_(?:width|height)\s*=\s*)'
    r'|(?P<cfg>config\.(?:thumbnail_width|thumbnail_height)\s*=\s*)'
    r'|(?P<dg>\bdefine\s+gui\.(?P<gname>\w+)\s*=\s*)'
    r'|(?P<ga>(?<![\w.])gui\.(?P<gan>\w+)\s*=\s*)'
    r'|(?P<dd>\b(?:define|default)\s+(?P<ddname>\w+)\s*=\s*)'
    r'|(?P<dl>\$\s+(?P<dsn>\w+)\s*=\s*)'
    r'|(?P<cl>\b(?:Null|Crop|im\.Crop|Borders|Composite|LiveComposite|Fixed|DustWall)\s*\()'
    r'|(?P<aq>\bat\s+(?:aqkorm|walkaway2?)\s*\()'
    r'|(?P<use>\buse\s+StoryExplainer_\w+\s*\()'
    r'|(?P<yv>\b(?:y_val|yk_val|yamulet_val|ycross_val)\s*\()'
    r'|(?P<ii>\bIncrementalInt\s*\()'
    r'|(?P<tt>\btooltip\s*\()'
    r'|(?P<hs>\bhotspot\s*\()'
    r'|(?P<dpos>"pos"\s*:\s*)'
    r'|(?P<tgt>\btarget\s*=\s*)'
    r'|(?P<ol>\boutlines\s*\[[^\]]*\])'
    r'|(?P<snow>\b(?:xspeed|yspeed|border)\s*=\s*)'
    r'|(?P<s1>1920\.0)'
    r'|(?P<s2>d_height - 1080)'
    # v4
    r'|(?P<cm>config\.mouse\s*\[[^\]]*\]\s*=\s*)'
    r'|(?P<sa>self\.(?P<san>_y|turnoff_area)\s*=\s*)'
    r'|(?P<pk>(?P<pkn>progress|speed_per_second|speed_boost|speed)\s*=\s*)'
    r'|(?P<sd>\bslide_distance\s*=\s*)'
    r'|(?P<ba>^\s*(?P<ban>' + '|'.join(sorted(BAREPIX, key=len, reverse=True)) + r'|SK_\w+)\s*=\s*)'
)
NUM = re.compile(r'(?<![\w.])-?\d+(?:\.\d+)?')
STR = re.compile(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'')

report = []

def halve_token(tok, star):
    if star:
        return tok
    if '.' in tok:
        v = float(tok)
        if abs(v) < 2.0:
            return tok
        return repr(v / 2.0)
    v = int(tok)
    if abs(v) < 2:
        return tok
    return str(round(v / 2))

def halve_nums(text, allow_calls=False, dotted=True):
    out = []
    i, n = 0, len(text)
    stack = []
    while i < n:
        c = text[i]
        if c in '"\'':
            m = STR.match(text, i)
            if m:
                out.append(m.group(0)); i = m.end(); continue
            out.append(c); i += 1; continue
        if c == '#':
            out.append(text[i:]); break
        if c == '(':
            j = i - 1
            while j >= 0 and (text[j].isalnum() or text[j] in '_.'):
                j -= 1
            name = text[j+1:i]
            if name and (name[-1].isalnum() or name[-1] in '_'):
                stack.append(('call', name))
            else:
                stack.append(('group', ''))
            out.append(c); i += 1; continue
        if c == ')':
            if stack: stack.pop()
            out.append(c); i += 1; continue
        m = NUM.match(text, i)
        if m and not (i > 0 and text[i-1] == '.'):
            tok = m.group(0)
            j = i - 1
            while j >= 0 and text[j] in ' \t':
                j -= 1
            star = j >= 0 and text[j] in '*/'
            if stack and stack[-1][0] == 'call' and not allow_calls:
                cname = stack[-1][1]
                if not (cname in PIXELCALLS or
                        (dotted and cname.rsplit('.', 1)[-1] in PIXELCALLS)):
                    out.append(tok); i = m.end(); continue
            out.append(halve_token(tok, star))
            i = m.end()
            continue
        out.append(c); i += 1
    return ''.join(out)

def balanced(text, i):
    depth = 0
    while i < len(text):
        c = text[i]
        if c in '"\'':
            m = STR.match(text, i)
            if m:
                i = m.end(); continue
        if c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return len(text)

def paren_delta(line):
    depth = 0
    i, n = 0, len(line)
    while i < n:
        c = line[i]
        if c in '"\'':
            m = STR.match(line, i)
            if m:
                i = m.end(); continue
        if c == '#':
            break
        if c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
        i += 1
    return depth

def scalar_end(text, i):
    n = len(text)
    while i < n and text[i] in ' \t':
        i += 1
    if i < n and text[i] == '=':
        i += 1
        while i < n and text[i] in ' \t':
            i += 1
    if i < n and text[i] == '(':
        return balanced(text, i)
    first_done = False
    depth = 0
    while i < n:
        c = text[i]
        if c in '"\'':
            m = STR.match(text, i)
            if m:
                i = m.end(); continue
        if c == '(':
            depth += 1; i += 1; first_done = True; continue
        if c == ')':
            if depth == 0:
                break
            depth -= 1; i += 1; continue
        if c == '#':
            break
        if depth == 0:
            if c in ',:':
                break
            if c in ' \t' and first_done:
                m = re.match(r'[A-Za-z_][A-Za-z0-9_]*', text[i:].lstrip())
                if m:
                    w = m.group(0)
                    lead = len(text[i:]) - len(text[i:].lstrip())
                    if w in STOPW:
                        break
                    i += lead + len(w)
                    continue
                i += 1; continue
        if not c.isspace():
            first_done = True
        i += 1
    return i

def halve_tag(m):
    v = int(m.group(1))
    h = round(v / 2)
    sign = '+' if (m.group(1)[0] == '+' and h > 0) else ('-' if h < 0 else '')
    return '{size=' + sign + str(abs(h)) + '}'

SNOWRE = re.compile(r'\b(xspeed|yspeed|border)(\s*=\s*)(\([^)]*\)|-?\d+(?:\.\d+)?)')

def snow_sub(m):
    return m.group(1) + m.group(2) + halve_nums(m.group(3))

def snow_pass(text):
    return SNOWRE.sub(snow_sub, text)

def snow_halve(text, allow_calls=False, dotted=True):
    """Halve pixel numbers exactly once.

    xspeed=/yspeed=/border= values must NOT be seen by halve_nums: their
    tuple form `yspeed=(60, 70)` is a bare group there and gets divided,
    then snow_pass divides it again -> x4. Mask them out of halve_nums and
    let snow_pass do the single division. (count= stays untouched either
    way: it is call-skipped inside SnowBlossom(...).)
    """
    parts = []
    def _mask(m):
        parts.append(m.group(0))
        return '\x00' + 'A' * len(parts) + '\x00'
    masked = SNOWRE.sub(_mask, text)
    out = halve_nums(masked, allow_calls=allow_calls, dotted=dotted)
    if not parts:
        return snow_pass(out)
    def _unmask(m):
        return snow_pass(parts[len(m.group(1)) - 1])
    return re.sub(r'\x00(A+)\x00', _unmask, out)

DDVAL = re.compile(r'\s*\(?\s*-?\d+(?:\.\d+)?(?:\s*[+-]\s*-?\d+(?:\.\d+)?)*\s*\)?\s*$')

def process_segment(seg, fname, lineno, str_ranges=None, cstart=None):
    edits = []
    covered = []
    for m in ANCH.finditer(seg):
        if cstart is not None and m.start() >= cstart:
            continue
        if str_ranges:
            ins = False
            for (ra, rb) in str_ranges:
                if ra < m.start() < rb:   # content inside string; anchors ON the opening quote (dpos) stay
                    ins = True
                    break
            if ins:
                continue
        if m.group('s1'):
            edits.append((m.start(), m.end(), '960.0')); covered.append((m.start(), m.end())); continue
        if m.group('s2'):
            edits.append((m.start(), m.end(), 'd_height - 544')); covered.append((m.start(), m.end())); continue
        if m.group('kw'):
            kw = m.group('kw')
            ts = m.end()
            while ts < len(seg) and seg[ts] in ' \t':
                ts += 1
            if ts < len(seg) and seg[ts] == '(':
                te = balanced(seg, ts)
                inner = seg[ts+1:te-1]
                if kw == 'xysize' and re.fullmatch(r'\s*1920\s*,\s*1080\s*', inner):
                    new = '(960, 544)'
                else:
                    new = '(' + halve_nums(inner) + ')'
                edits.append((ts, te, new)); covered.append((m.start(), te))
            else:
                e = scalar_end(seg, m.end())
                if e > m.end():
                    new = halve_nums(seg[m.end():e])
                    if new != seg[m.end():e]:
                        edits.append((m.end(), e, new))
                    covered.append((m.start(), e))
            continue
        if m.group('dot'):
            e = scalar_end(seg, m.end())
            if e > m.end():
                new = halve_nums(seg[m.end():e])
                if new != seg[m.end():e]:
                    edits.append((m.end(), e, new))
                covered.append((m.start(), e))
            continue
        if m.group('adj') or m.group('gi'):
            s = m.end() - 1
            e = balanced(seg, s)
            inner = seg[s+1:e-1]
            if m.group('gi') and re.search(r'\b1920\b', inner) and re.search(r'\b1080\b', inner):
                new = '960, 544'
            else:
                new = halve_nums(inner, allow_calls=True)
            if new != inner:
                edits.append((s+1, e-1, new))
            covered.append((m.start(), e))
            continue
        if m.group('cf'):
            which = 'width' if 'width' in m.group(0) else 'height'
            e = scalar_end(seg, m.end())
            tgt = '960' if which == 'width' else '544'
            mm = NUM.search(seg, m.end(), e)
            if mm and mm.group(0) != tgt:
                edits.append((mm.start(), mm.end(), tgt))
            covered.append((m.start(), e))
            continue
        if m.group('cfg'):
            e = scalar_end(seg, m.end())
            if e > m.end():
                new = halve_nums(seg[m.end():e])
                if new != seg[m.end():e]:
                    edits.append((m.end(), e, new))
                covered.append((m.start(), e))
            continue
        if m.group('dg'):
            name = m.group('gname')
            e = scalar_end(seg, m.end())
            if name.endswith(GUI_SUFFIX):
                new = halve_nums(seg[m.end():e], allow_calls=True)
                if new != seg[m.end():e]:
                    edits.append((m.end(), e, new))
                covered.append((m.start(), e))
            continue
        if m.group('ga'):
            name = m.group('gan')
            e = scalar_end(seg, m.end())
            if name.endswith(GUI_SUFFIX):
                new = halve_nums(seg[m.end():e], allow_calls=True)
                if new != seg[m.end():e]:
                    edits.append((m.end(), e, new))
                covered.append((m.start(), e))
            continue
        if m.group('dd'):
            name = m.group('ddname')
            e = scalar_end(seg, m.end())
            if name in HALVE_SET or SKPIX_RE.match(name):
                new = halve_nums(seg[m.end():e])
                if new != seg[m.end():e]:
                    edits.append((m.end(), e, new))
                covered.append((m.start(), e))
            else:
                val = seg[m.end():e]
                if val and DDVAL.fullmatch(val):
                    report.append('%s:%d: UNHANDLED define/default %s = %s' % (fname, lineno, name, val.strip()[:60]))
            continue
        if m.group('dl'):
            name = m.group('dsn')
            e = scalar_end(seg, m.end())
            if name in PIXEL_DOLLAR or SKPIX_RE.match(name):
                new = halve_nums(seg[m.end():e])
                if new != seg[m.end():e]:
                    edits.append((m.end(), e, new))
                covered.append((m.start(), e))
            elif name.startswith('SK_'):
                covered.append((m.start(), e))   # time/state SK_ values: keep, silence RAW
            continue
        if m.group('use') or m.group('yv') or m.group('ii') or m.group('tt') or m.group('hs'):
            s = m.end() - 1
            e = balanced(seg, s)
            inner = seg[s+1:e-1]
            new = halve_nums(inner)
            if new != inner:
                edits.append((s+1, e-1, new))
            covered.append((m.start(), e))
            continue
        if m.group('snow'):
            e = scalar_end(seg, m.end())
            if e > m.end():
                new = halve_nums(seg[m.end():e])
                if new != seg[m.end():e]:
                    edits.append((m.end(), e, new))
                covered.append((m.start(), e))
            continue
        if m.group('dpos'):
            e = scalar_end(seg, m.end())
            val = seg[m.end():e]
            fm = re.search(r'\(([^,)]*)', val)
            firstcomp = fm.group(1) if fm else val
            pixel = any(abs(float(x)) >= 2 for x in NUM.findall(firstcomp))
            if pixel:
                new = halve_nums(val)
                if new != val:
                    edits.append((m.end(), e, new))
            covered.append((m.start(), e))
            continue
        if m.group('tgt'):
            e = scalar_end(seg, m.end())
            if e > m.end():
                new = halve_nums(seg[m.end():e])
                if new != seg[m.end():e]:
                    edits.append((m.end(), e, new))
                covered.append((m.start(), e))
            continue
        if m.group('ol'):
            g = m.group(0)
            s0 = g.index('[')
            inner = g[s0+1:-1]
            new = halve_nums(inner)
            if new != inner:
                edits.append((m.start()+s0+1, m.end()-1, new))
            covered.append((m.start(), m.end()))
            continue
        if m.group('cl'):
            cname = m.group(0).rstrip('(').split()[-1]
            s = m.end() - 1
            e = balanced(seg, s)
            inner = seg[s+1:e-1]
            if cname == 'Null':
                parts = []
                depth = 0; st = 0
                for idx, ch in enumerate(inner):
                    if ch == '(':
                        depth += 1
                    elif ch == ')':
                        depth -= 1
                    elif ch == ',' and depth == 0:
                        parts.append((st, idx)); st = idx + 1
                parts.append((st, len(inner)))
                new_inner = inner
                for pi in (min(1, len(parts)-1), 0):
                    if pi >= len(parts): continue
                    a, b = parts[pi]
                    chunk = inner[a:b]
                    t = chunk.strip()
                    if re.fullmatch(r'1920|1080', t):
                        repl = '960' if t == '1920' else '544'
                        new_chunk = chunk.replace(t, repl)
                    else:
                        new_chunk = halve_nums(chunk)
                    if new_chunk != chunk:
                        new_inner = new_inner[:a] + new_chunk + new_inner[b:]
                if new_inner != inner:
                    edits.append((s+1, e-1, new_inner))
                covered.append((m.start(), e))
                continue
            if cname in ('Crop', 'im.Crop', 'Borders'):
                new = halve_nums(inner)
                if new != inner:
                    edits.append((s+1, e-1, new))
                covered.append((m.start(), e))
                continue
            new = snow_halve(inner)
            if new != inner:
                edits.append((s+1, e-1, new))
            covered.append((m.start(), e))
            continue
        if m.group('aq'):
            s = m.end() - 1
            e = balanced(seg, s)
            inner = seg[s+1:e-1]
            am = re.match(r'\bat\s+(\w+)\s*\(', m.group(0))
            aname = am.group(1) if am else ''
            maxpos = 99
            if aname == 'walkaway2':
                maxpos = 1      # 2nd positional = appear (time)
            elif aname == 'walkaway':
                maxpos = 2      # diff_x, diff_y; appear is kw-only
            parts = []
            depth = 0; st = 0
            for idx, ch in enumerate(inner):
                if ch == '(':
                    depth += 1
                elif ch == ')':
                    depth -= 1
                elif ch == ',' and depth == 0:
                    parts.append((st, idx)); st = idx + 1
            parts.append((st, len(inner)))
            ispos = []
            for (a, b) in parts:
                ispos.append(not re.match(r'\s*\w+\s*=', inner[a:b]))
            pidx = {}
            pi = 0
            for idx in range(len(parts)):
                if ispos[idx]:
                    pidx[idx] = pi
                    pi += 1
            new_inner = inner
            for idx in reversed(range(len(parts))):
                a, b = parts[idx]
                chunk = inner[a:b]
                km = re.match(r'\s*(\w+)\s*=\s*(.*)$', chunk, re.S)
                if km:
                    if km.group(1) in AQQW:
                        new_chunk = chunk[:km.start(2)] + halve_nums(km.group(2))
                    else:
                        new_chunk = chunk
                elif pidx.get(idx, 99) < maxpos:
                    new_chunk = halve_nums(chunk)
                else:
                    new_chunk = chunk
                if new_chunk != chunk:
                    new_inner = new_inner[:a] + new_chunk + new_inner[b:]
            if new_inner != inner:
                edits.append((s+1, e-1, new_inner))
            covered.append((m.start(), e))
            continue
        # ---- v4 handlers ----
        if m.group('ba'):
            name = m.group('ban')
            e = scalar_end(seg, m.end())
            covered.append((m.start(), e))
            if name in BAREPIX or SKPIX_RE.match(name):
                new = halve_nums(seg[m.end():e], allow_calls=(name in CALLPIX))
                if new != seg[m.end():e]:
                    edits.append((m.end(), e, new))
            continue
        if m.group('sa'):
            e = scalar_end(seg, m.end())
            if e > m.end():
                new = halve_nums(seg[m.end():e])
                if new != seg[m.end():e]:
                    edits.append((m.end(), e, new))
            covered.append((m.start(), e))
            continue
        if m.group('cm'):
            e = scalar_end(seg, m.end())
            if e > m.end():
                new = halve_nums(seg[m.end():e])
                if new != seg[m.end():e]:
                    edits.append((m.end(), e, new))
            covered.append((m.start(), e))
            continue
        if m.group('pk'):
            e = scalar_end(seg, m.end())
            val = seg[m.end():e]
            name = m.group('pkn')
            covered.append((m.start(), e))
            # bare `speed = <scalar>` (RotateText deg/s, WaveShader, polaroid) is NOT pixel:
            # only tuple RHS `speed = (-30, 50)` (puzKatyaSettings) is halved.
            if not (name == 'speed' and not val.lstrip().startswith('(')):
                new = halve_nums(val)
                if new != val:
                    edits.append((m.end(), e, new))
            continue
        if m.group('sd'):
            e = scalar_end(seg, m.end())
            if e > m.end():
                new = halve_nums(seg[m.end():e])
                if new != seg[m.end():e]:
                    edits.append((m.end(), e, new))
            covered.append((m.start(), e))
            continue
    # drop nested/overlapping edits: keep outermost (earliest start, longest)
    edits.sort(key=lambda t: (t[0], -t[1]))
    filt = []
    last = -1
    for ed in edits:
        if ed[0] >= last:
            filt.append(ed)
            last = ed[1]
    for (a, b, new) in sorted(filt, key=lambda t: -t[0]):
        seg = seg[:a] + new + seg[b:]
    return seg, filt, covered

def write_atomic(path, data):
    tmp = path + '.pbt'
    with open(tmp, 'w', encoding='utf-8', newline='') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)

def str_ranges(line):
    return [(m.start(), m.end()) for m in STR.finditer(line)]

def comment_pos(line, ranges):
    for i, c in enumerate(line):
        if c == '#':
            if not any(a <= i < b for a, b in ranges):
                return i
    return len(line)

def process_file(path, mode):
    rel = os.path.relpath(path, ROOT)
    with open(path, encoding='utf-8') as f:
        lines = f.read().split('\n')
    changed = 0
    cont = 0
    for li in range(len(lines)):
        line = lines[li]
        if not line:
            continue
        ranges = str_ranges(line)
        cstart = comment_pos(line, ranges)
        was_cont = cont > 0
        delta = paren_delta(line)
        if was_cont:
            head, tail = line[:cstart], line[cstart:]
            # dotted=False on blind continuation: logic renpy.random.randint etc. stay safe
            newl = (snow_halve(head, dotted=False) + tail) if head else line
            cov = [(0, len(head))]
        else:
            newl, edits, cov = process_segment(line, rel, li + 1, ranges, cstart)
            newl = re.sub(r'\{size=([+-]?\d+)\}', halve_tag, newl)
        if mode == 'audit':
            if not was_cont:
                for nm in NUM.finditer(line):
                    s0 = nm.start()
                    if any(a <= s0 < b for a, b in ranges):
                        continue
                    if s0 >= cstart:
                        continue
                    if any(cs <= s0 < ce for (cs, ce) in cov):
                        continue
                    tok = nm.group(0)
                    if '.' in tok:
                        if abs(float(tok)) < 2.0: continue
                    else:
                        if abs(int(tok)) < 2: continue
                    j = s0 - 1
                    while j >= 0 and line[j] in ' \t':
                        j -= 1
                    if j >= 0 and line[j] in '*/':
                        continue
                    report.append('%s:%d: RAW %s | %s' % (rel, li + 1, tok, line.strip()[:110]))
            if was_cont:
                cont += delta
                if cont < 0:
                    cont = 0
            elif delta > 0 and cov:
                cont = delta
            continue
        if newl != line:
            lines[li] = newl
            changed += 1
        if was_cont:
            cont += delta
            if cont < 0:
                cont = 0
        elif delta > 0 and cov:
            cont = delta
    if mode != 'audit':
        if changed:
            write_atomic(path, '\n'.join(lines))
        return changed
    return 0

def scale_file(root, path):
    """Scales one .rpy file in place. Returns the number of lines that changed."""

    global ROOT
    ROOT = root
    return process_file(path, 'apply')
