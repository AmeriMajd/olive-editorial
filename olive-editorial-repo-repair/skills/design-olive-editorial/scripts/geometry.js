/* Static print-layout observations. These are conservative boxes, not ink bounds. */
() => {
  const tolerance = 1; // CSS px, deliberately above normal subpixel rounding.
  const frames = [...document.querySelectorAll('[data-page]')];
  const frameNumber = new Map(frames.map((e, i) => [e, i + 1]));
  const errors = [];
  const textRuns = [];
  const pseudoRuns = [];
  const graphics = [];
  const pageRects = new Map(frames.map(e => [e, e.getBoundingClientRect()]));
  const css = e => getComputedStyle(e);
  const rect = r => ({left:r.left, top:r.top, right:r.right, bottom:r.bottom, width:r.width, height:r.height});
  const relative = (r, f) => ({left:r.left-f.left, top:r.top-f.top, right:r.right-f.left, bottom:r.bottom-f.top, width:r.width, height:r.height});
  const outside = (r, b) => r.left < b.left-tolerance || r.right > b.right+tolerance || r.top < b.top-tolerance || r.bottom > b.bottom+tolerance;
  const intersects = (a, b) => Math.min(a.right,b.right)-Math.max(a.left,b.left) > tolerance && Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top) > tolerance;
  const selector = e => {
    const parts = [];
    while (e && e.nodeType === Node.ELEMENT_NODE) {
      const tag = e.localName;
      const siblings = e.parentElement ? [...e.parentElement.children].filter(x => x.localName === tag) : [e];
      parts.unshift(tag + ':nth-of-type(' + (siblings.indexOf(e)+1) + ')');
      e = e.parentElement;
    }
    return parts.join(' > ');
  };
  const visible = e => {
    if (!e || e.closest('defs,clipPath,mask,pattern,symbol,metadata,title,desc,head,template')) return false;
    for (let n=e; n; n=n.parentElement) {
      const s=css(n);
      if (s.display === 'none' || s.visibility === 'hidden' || s.visibility === 'collapse' || Number(s.opacity) === 0) return false;
    }
    return true;
  };
  const boundaries = (e, frame) => {
    const found=[];
    for(let n=e; n && n!==frame; n=n.parentElement) {
      if(n.hasAttribute('data-qa-boundary')) found.push({selector:selector(n), rect:rect(n.getBoundingClientRect())});
    }
    return found;
  };
  const footers = new Map(frames.map(frame => [frame, [...frame.querySelectorAll('[data-footer]')].filter(visible)]));
  const add = (code, message, element, frame, extra={}) => errors.push({code, message, page:frameNumber.get(frame) || null, selector:selector(element), ...extra});
  const assess = (r, element, frame, kind, sample='') => {
    const f=pageRects.get(frame);
    if(outside(r,f)) add('frame_overflow', kind+' extends beyond its data-page border box.', element, frame, {kind, text:sample, bounds:relative(r,f)});
    if(kind === 'text') {
      for(const boundary of boundaries(element,frame)) {
        if(outside(r,boundary.rect)) add('text_boundary_overflow', 'Text extends beyond a data-qa-boundary border box.', element, frame, {text:sample, boundary:boundary.selector, bounds:relative(r,boundary.rect)});
      }
    }
    for(const footer of footers.get(frame)) {
      if(footer.contains(element) || element.contains(footer)) continue;
      const fr=footer.getBoundingClientRect();
      if(intersects(r,fr)) add('footer_intersection', kind+' intersects a protected data-footer region.', element, frame, {kind, text:sample, footer:selector(footer), bounds:relative(r,f), footer_bounds:relative(fr,f)});
    }
  };
  for(const frame of frames) {
    const b=pageRects.get(frame);
    if(frame.parentElement.closest('[data-page]')) add('nested_pages','Exported data-page elements cannot be nested.',frame,frame);
    if(!visible(frame) || b.width<=0 || b.height<=0) add('hidden_page','Every data-page must have visible nonzero dimensions.',frame,frame);
    for(let n=frame;n;n=n.parentElement) {
      if(css(n).transform!=='none') {add('page_transform','Transforms on data-page or its ancestors make export dimensions ambiguous.',frame,frame);break;}
    }
  }
  const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
  while(walker.nextNode()) {
    const node=walker.currentNode, element=node.parentElement;
    if(!node.textContent.trim() || !visible(element) || element.closest('script,style')) continue;
    const range=document.createRange(); range.selectNodeContents(node);
    const boxes=[...range.getClientRects()].filter(r=>r.width>0 && r.height>0);
    if(!boxes.length) continue;
    const frame=element.closest('[data-page]');
    const sample=node.textContent.trim().slice(0,140);
    if(!frame) {add('unexported_text','Visible text is outside every data-page.',element,null,{text:sample});continue;}
    const s=css(element);
    const run={
      selector:selector(element), node_index:[...element.childNodes].indexOf(node), page:frameNumber.get(frame),
      text:node.textContent, family:s.fontFamily, weight:s.fontWeight, style:s.fontStyle, size:s.fontSize,
      font_synthesis:s.fontSynthesis, rects:boxes.map(rect), boundaries:boundaries(element,frame),
    };
    textRuns.push(run);
    for(const r of boxes) assess(r,element,frame,'text',sample);
  }
  for(const element of document.body.querySelectorAll('*')) {
    if(!visible(element)) continue;
    const frame=element.closest('[data-page]');
    const s=css(element);
    if(frame && ['fixed','sticky'].includes(s.position)) add('unstable_position','Use page-relative positioning rather than fixed or sticky elements.',element,frame);
    const insideSVG=element.namespaceURI==='http://www.w3.org/2000/svg' && element.localName!=='svg';
    const b=element.getBoundingClientRect();
    if(frame && element!==frame && !insideSVG && b.width>0 && b.height>0) {
      let effective={left:b.left,top:b.top,right:b.right,bottom:b.bottom};
      for(let p=element.parentElement;p && p!==frame;p=p.parentElement) {
        const ps=css(p),pb=p.getBoundingClientRect();
        if(['hidden','clip','auto','scroll'].includes(ps.overflowX)) {effective.left=Math.max(effective.left,pb.left);effective.right=Math.min(effective.right,pb.right);}
        if(['hidden','clip','auto','scroll'].includes(ps.overflowY)) {effective.top=Math.max(effective.top,pb.top);effective.bottom=Math.min(effective.bottom,pb.bottom);}
      }
      if(effective.right>effective.left && effective.bottom>effective.top && outside(effective,pageRects.get(frame))) {
        add('element_frame_overflow','A visible element box extends beyond its page; inner clipping is respected.',element,frame,{bounds:relative(effective,pageRects.get(frame))});
      }
    }
    const isGraphic=element.localName==='img' || (element.localName==='svg' && !element.parentElement.closest('svg')) || (element.localName==='input' && element.type==='image');
    if(isGraphic && b.width>0 && b.height>0) {
      if(!frame) add('unexported_graphic','A visible image or SVG is outside every data-page.',element,null);
      else {
        graphics.push({page:frameNumber.get(frame),selector:selector(element),bounds:relative(b,pageRects.get(frame))});
        assess(b,element,frame,'graphic');
      }
    }
    if(!frame || b.width<=0 || b.height<=0 || insideSVG) continue;
    for(const pseudo of ['before','after','marker']) {
      const ps=getComputedStyle(element,'::'+pseudo);
      const content=ps.content;
      const marker=pseudo==='marker' && s.display==='list-item' && s.listStyleType!=='none';
      if(ps.display==='none' || ps.visibility==='hidden' || Number(ps.opacity)===0) continue;
      if(!marker && ['none','normal','""',"''"].includes(content)) continue;
      pseudoRuns.push({selector:selector(element),pseudo,page:frameNumber.get(frame),content,
        family:ps.fontFamily,weight:ps.fontWeight,style:ps.fontStyle,size:ps.fontSize,
        boundaries:boundaries(element,frame),footer_member:!!element.closest('[data-footer]'),
        footer_ancestor:!!element.querySelector('[data-footer]')});
    }
  }
  for(const node of document.querySelectorAll('use, image, feImage')) {
    const href=node.getAttribute('href') || node.getAttribute('xlink:href') || '';
    if(!href) add('missing_svg_reference','An SVG image/use has no target.',node,node.closest('[data-page]'));
    else if(href.startsWith('#') && !document.getElementById(href.slice(1))) add('missing_svg_reference','An SVG fragment target does not exist.',node,node.closest('[data-page]'),{href});
  }
  return {
    tolerance_css_px:tolerance,
    pages:frames.map((e,i)=>({number:i+1,selector:selector(e),rect:rect(pageRects.get(e)),
      footer_rects:footers.get(e).map(f=>({selector:selector(f),rect:rect(f.getBoundingClientRect())}))})),
    errors,text_runs:textRuns,pseudo_runs:pseudoRuns,graphics,
    body:{family:css(document.body).fontFamily,weight:css(document.body).fontWeight},
    font_faces:[...document.fonts].map(f=>({family:f.family,weight:f.weight,style:f.style,status:f.status})),
    images:[...document.images].map(i=>({loaded:i.complete && i.naturalWidth>0,width:i.naturalWidth,height:i.naturalHeight})),
  };
}
