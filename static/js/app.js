const $ = (id) => document.getElementById(id);
let pageRequestController;
let insightChart;

function toast(message, type='success') {
  const area = $('toastArea'); if(!area) return;
  const el = document.createElement('div'); el.className = `toast show text-bg-${type==='error'?'danger':'dark'} border-0`;
  el.innerHTML = `<div class="d-flex"><div class="toast-body"></div><button class="btn-close btn-close-white me-2 m-auto"></button></div>`;
  el.querySelector('.toast-body').textContent = message;
  el.querySelector('button').onclick = () => el.remove(); area.appendChild(el);
  setTimeout(()=>el.remove(),4500);
}
async function apiPost(path, payload) {
  const res = await fetch(`${window.RM_API}${path}`, {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
  const data = await res.json(); if(!res.ok || !data.ok) throw new Error(data.error || 'Request failed'); return data;
}
function renderMarkdown(text){return window.marked ? marked.parse(text) : text.replaceAll('<','&lt;').replaceAll('>','&gt;');}
function copyElement(id){const el=$(id); if(el) navigator.clipboard.writeText(el.innerText).then(()=>toast('Copied to clipboard.'));}
function addSaveButton(parent,title,content,source){
  const button=document.createElement('button');button.type='button';button.className='btn btn-sm btn-outline-secondary mt-2';button.textContent='Save to Saved Research';
  button.addEventListener('click',()=>saveResearch(title,content,source,button));parent.appendChild(button);
}
async function saveResearch(title,content,source,button){
  try{await apiPost('/saved',{title,content,source});if(button){button.textContent='Saved';button.disabled=true}toast('Saved to Saved Research.')}catch(error){toast(error.message,'error')}
}
async function saveChatMessage(messageId,button){
  try{await apiPost(`/saved/messages/${encodeURIComponent(messageId)}`,{});button.textContent='Saved';button.disabled=true;toast('Saved to Saved Research.')}catch(error){toast(error.message,'error')}
}
async function deleteSaved(id){
  try{const response=await fetch(`${window.RM_API}/saved/${encodeURIComponent(id)}`,{method:'DELETE'});const data=await response.json();if(!response.ok||!data.ok)throw new Error(data.error||'Could not remove saved research.');$(`saved-${id}`)?.remove();if(!$('savedResearchList')?.querySelector('.result-card'))$('savedResearchList').innerHTML='<div class="empty-state" id="emptySaved"><i class="bi bi-bookmark-star"></i><h4>Your saved space is empty</h4><p>Save a chat answer or generate key findings to keep useful research here.</p></div>'}catch(error){toast(error.message,'error')}
}
async function openChat(chatId,button){
  if(button)button.disabled=true;
  try{await apiPost(`/chats/${encodeURIComponent(chatId)}/open`,{});await navigateTo('/chat')}
  catch(error){if(button)button.disabled=false;toast(error.message,'error')}
}
async function deleteChat(chatId,button){
  if(!confirm('Delete this conversation and its messages?'))return;
  if(button)button.disabled=true;
  try{const response=await fetch(`${window.RM_API}/chats/${encodeURIComponent(chatId)}`,{method:'DELETE'});const data=await response.json();if(!response.ok||!data.ok)throw new Error(data.error||'Could not delete this conversation.');$(`chat-${chatId}`)?.remove();if(!$('chatHistoryList')?.querySelector('.chat-history-row'))$('chatHistoryList').innerHTML='<div class="empty-state" id="emptyChatHistory"><i class="bi bi-clock-history"></i><h4>No conversations yet</h4><p>Start a chat and it will appear here by its conversation name.</p><a class="btn btn-primary btn-sm" href="/chat">Start a chat</a></div>';toast('Conversation deleted.')}
  catch(error){if(button)button.disabled=false;toast(error.message,'error')}
}
async function startNewChat(){
  try{await apiPost('/chats',{});await navigateTo('/chat',{replace:true})}
  catch(error){toast(error.message,'error')}
}
async function deleteDocument(id){if(!confirm('Delete this document from your local library?'))return;try{const r=await fetch(`${window.RM_API}/documents/${id}`,{method:'DELETE'});const d=await r.json();if(!d.ok)throw new Error(d.error);await navigateTo(location.href,{replace:true})}catch(e){toast(e.message,'error')}}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}

function closeMenu(){
  $('sidebar')?.classList.remove('open');$('sidebarBackdrop')?.classList.remove('visible');
  $('menuToggle')?.setAttribute('aria-expanded','false');document.body.classList.remove('menu-open');
}
function setActiveNavigation(path){
  const current=path.replace(/\/$/,'')||'/overview';
  document.querySelectorAll('#sidebar .nav-link').forEach(link=>{
    const active=new URL(link.href,location.origin).pathname.replace(/\/$/,'')===current;
    link.classList.toggle('active',active);
    if(active)link.setAttribute('aria-current','page');else link.removeAttribute('aria-current');
  });
}
async function navigateTo(href,{replace=false,popstate=false}={}){
  const target=new URL(href,location.href);
  if(target.origin!==location.origin)return;
  pageRequestController?.abort();pageRequestController=new AbortController();
  document.body.classList.add('page-loading');
  try{
    const response=await fetch(target.href,{signal:pageRequestController.signal,headers:{'X-Requested-With':'fetch'}});
    if(!response.ok)throw new Error(`Page request failed (${response.status})`);
    const html=await response.text();
    const nextDocument=new DOMParser().parseFromString(html,'text/html');
    const nextView=nextDocument.querySelector('#pageView');
    if(!nextView)throw new Error('Page content was not found');
    const currentView=$('pageView');
    if(!currentView)throw new Error('Page container was not found');
    currentView.replaceWith(nextView);
    document.title=nextDocument.title;
    const nextCrumb=nextDocument.querySelector('.crumb strong');
    const crumb=document.querySelector('.crumb strong');if(nextCrumb&&crumb)crumb.textContent=nextCrumb.textContent;
    const finalUrl=new URL(response.url);
    if(!popstate){if(replace)history.replaceState({},'',finalUrl);else history.pushState({},'',finalUrl)}
    setActiveNavigation(finalUrl.pathname);closeMenu();
    if(insightChart){insightChart.destroy();insightChart=undefined}
    initPage();
  }catch(error){
    if(error.name==='AbortError')return;
    if(popstate)location.reload();else location.assign(target.href);
  }finally{document.body.classList.remove('page-loading')}
}

function ensureChartJs(){
  if(window.Chart)return Promise.resolve();
  if(window.rmChartJsLoading)return window.rmChartJsLoading;
  window.rmChartJsLoading=new Promise((resolve,reject)=>{
    const script=document.createElement('script');script.src='https://cdn.jsdelivr.net/npm/chart.js';
    script.onload=resolve;script.onerror=()=>reject(new Error('Chart library could not be loaded.'));
    document.head.appendChild(script);
  });
  return window.rmChartJsLoading;
}
async function initInsightChart(){
  const canvas=$('insightChart');if(!canvas)return;
  try{
    await ensureChartJs();
    if($('insightChart')!==canvas)return;
    insightChart=new Chart(canvas,{type:'bar',data:{labels:['Documents','Chats','Reports','Findings'],datasets:[{label:'Workspace activity',data:[canvas.dataset.docs,canvas.dataset.chats,canvas.dataset.reports,canvas.dataset.findings].map(Number),backgroundColor:['#FF7043','#FF9A72','#D94E2B','#FFC1A9'],borderRadius:8,maxBarThickness:54}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{x:{ticks:{minRotation:0,maxRotation:0,autoSkip:false,color:'#92949B',font:{size:10}},grid:{color:'rgba(255,255,255,.025)'}},y:{beginAtZero:true,ticks:{precision:0,color:'#92949B'},grid:{color:'#303239'}}}}});
  }catch(error){const panel=canvas.closest('.insight-chart-wrap');if(panel)panel.textContent=error.message}
}

function initPage(){
  document.querySelectorAll('#pageView [data-render-markdown]').forEach(el=>{el.innerHTML=renderMarkdown(el.textContent||'')});
  document.querySelectorAll('#pageView .save-message-btn').forEach(button=>button.addEventListener('click',()=>saveChatMessage(button.dataset.messageId,button)));
  document.querySelectorAll('#pageView .open-chat-btn').forEach(button=>button.addEventListener('click',()=>openChat(button.dataset.chatId,button)));
  document.querySelectorAll('#pageView .delete-chat-btn').forEach(button=>button.addEventListener('click',()=>deleteChat(button.dataset.chatId,button)));
  $('newChatButton')?.addEventListener('click',startNewChat);
  $('docFilter')?.addEventListener('input',e=>{document.querySelectorAll('#docTable tbody tr').forEach(r=>r.style.display=r.innerText.toLowerCase().includes(e.target.value.toLowerCase())?'':'none')});
  const input=$('fileInput');
  input?.addEventListener('change',()=>{const f=input.files[0];if(f){$('selectedFile').classList.remove('d-none');$('selectedFile').textContent=`Selected: ${f.name} (${(f.size/1024/1024).toFixed(2)} MB)`}});
  $('uploadForm')?.addEventListener('submit',async e=>{e.preventDefault();if(!input.files[0])return toast('Choose a file first.','error');const fd=new FormData();fd.append('file',input.files[0]);const progress=$('uploadProgress');progress.classList.remove('d-none');try{const xhr=new XMLHttpRequest();xhr.open('POST',`${window.RM_API}/upload`);xhr.upload.onprogress=e=>{if(e.lengthComputable)progress.querySelector('.progress-bar').style.width=`${e.loaded/e.total*100}%`};xhr.onload=()=>{progress.classList.add('d-none');let d;try{d=JSON.parse(xhr.responseText)}catch(err){toast('The server returned an unreadable response.','error');return}if(!d.ok){toast(d.error,'error');return}const warning=d.warning?`<div class="alert alert-warning mt-2">${escapeHtml(d.warning)}</div>`:'';const message=d.duplicate?'Already in your library':'Uploaded';$('uploadResult').innerHTML=`<div class="alert alert-success">${message}: <b>${escapeHtml(d.document.name)}</b>. Status: ${escapeHtml(d.document.status)}</div>${warning}`;input.value='';$('selectedFile').classList.add('d-none')};xhr.onerror=()=>{progress.classList.add('d-none');toast('Upload connection failed.','error')};xhr.send(fd)}catch(err){progress.classList.add('d-none');toast(err.message,'error')}});
  $('searchForm')?.addEventListener('submit',async e=>{e.preventDefault();const q=$('searchQuery').value.trim();if(!q)return;const box=$('searchResults');box.innerHTML='<div class="small text-muted">Searching your research library...</div>';try{const d=await apiPost('/search',{query:q});$('searchMeta').textContent=`Search mode: ${d.mode}`;box.innerHTML=d.results.length?d.results.map(r=>`<div class="result-card"><b>${escapeHtml(r.document||'Source document')} · Page ${r.page||'—'}</b><div class="result-meta">Relevance: ${r.score}</div><p>${escapeHtml(r.text||'')}</p></div>`).join(''):'<div class="empty-state compact">No matching passages found.</div>'}catch(err){box.textContent=err.message;toast(err.message,'error')}});
  $('chatForm')?.addEventListener('submit',async e=>{e.preventDefault();const q=$('chatQuestion').value.trim();if(!q)return;const box=$('chatMessages');const user=document.createElement('div');user.className='user-bubble';user.textContent=q;box.appendChild(user);$('chatQuestion').value='';const pending=document.createElement('div');pending.className='assistant-bubble';pending.textContent='Researching your documents...';box.appendChild(pending);box.scrollTop=box.scrollHeight;try{const d=await apiPost('/chat',{question:q});pending.innerHTML=renderMarkdown(d.answer);if(d.warning){const note=document.createElement('div');note.className='composer-hint';note.textContent=d.warning;box.appendChild(note)}if(d.message_id){const saveButton=document.createElement('button');saveButton.type='button';saveButton.className='btn btn-sm btn-outline-secondary align-self-start';saveButton.textContent='Save answer';saveButton.addEventListener('click',()=>saveChatMessage(d.message_id,saveButton));box.appendChild(saveButton)}}catch(err){pending.textContent=err.message;toast(err.message,'error')}box.scrollTop=box.scrollHeight});
  $('summaryForm')?.addEventListener('submit',async e=>{e.preventDefault();const style=$('summaryStyle').value;const out=$('summaryOutput');out.textContent='Generating summary...';try{const d=await apiPost('/action',{action:'summary',instruction:`Generate a ${style}.`});out.innerHTML=renderMarkdown(d.result);if(d.warning){const note=document.createElement('div');note.className='note-box mt-2';note.textContent=d.warning;out.appendChild(note)}addSaveButton(out,`${style} research summary`,d.result,'Research Summaries')}catch(err){out.textContent=err.message;toast(err.message,'error')}});
  $('reportForm')?.addEventListener('submit',async e=>{e.preventDefault();const fmt=e.submitter?.dataset.format||'pdf';try{const d=await apiPost('/reports',{title:$('reportTitle').value,content:$('reportContent').value,format:fmt});$('reportResult').innerHTML=`<a class="btn btn-sm btn-success" href="${d.download_url}">Download ${fmt.toUpperCase()}</a>`;toast('Report exported.')}catch(err){toast(err.message,'error')}});
  initInsightChart();checkStatus();
}

document.addEventListener('DOMContentLoaded',()=>{
  $('menuToggle')?.addEventListener('click',()=>{
    const open=!$('sidebar')?.classList.contains('open');$('sidebar')?.classList.toggle('open',open);
    $('sidebarBackdrop')?.classList.toggle('visible',open);$('menuToggle')?.setAttribute('aria-expanded',String(open));
    document.body.classList.toggle('menu-open',open);
  });
  $('sidebarBackdrop')?.addEventListener('click',closeMenu);
  document.addEventListener('keydown',e=>{if(e.key==='Escape')closeMenu()});
  document.addEventListener('click',e=>{
    const link=e.target.closest('a[href]');if(!link||e.defaultPrevented||e.button!==0||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey||link.target||link.hasAttribute('download'))return;
    const target=new URL(link.href,location.href);
    if(target.origin!==location.origin||!/^\/(?:[a-z_]+)?\/?$/.test(target.pathname))return;
    e.preventDefault();navigateTo(target.href);
  });
  window.addEventListener('popstate',()=>navigateTo(location.href,{popstate:true}));
  setActiveNavigation(location.pathname);initPage();
  requestAnimationFrame(()=>{
    const sidebar=$('sidebar'),active=sidebar?.querySelector('.nav-link.active');if(!active)return;
    const box=sidebar.getBoundingClientRect(),item=active.getBoundingClientRect();
    if(item.bottom>box.bottom)sidebar.scrollTop+=item.bottom-box.bottom;
    else if(item.top<box.top)sidebar.scrollTop-=box.top-item.top;
  });
});

async function runAction(action,instruction){const out=$('actionOutput');if(!out)return;out.textContent='Working on your research...';try{const d=await apiPost('/action',{action,instruction});out.innerHTML=renderMarkdown(d.result);if(d.warning){const note=document.createElement('div');note.className='note-box mt-2';note.textContent=d.warning;out.appendChild(note)}if(d.finding){const note=document.createElement('div');note.className='alert alert-success mt-2';note.textContent='Saved automatically to Key Findings and Saved Research.';out.appendChild(note);appendFinding(d.finding)}else addSaveButton(out,instruction.slice(0,120)||'Research result',d.result,'AI Action Center')}catch(e){out.textContent=e.message;toast(e.message,'error')}}
function appendFinding(finding){const list=$('savedFindingsList');if(!list)return;$('noSavedFindings')?.remove();const card=document.createElement('article');card.className='result-card';const meta=document.createElement('div');meta.className='result-meta';meta.textContent=`${finding.source||'Key Findings'} · ${finding.created_at||'Just now'}${finding.mode==='local_fallback'?' · Local source excerpts':''}`;const title=document.createElement('b');title.textContent=finding.title;const content=document.createElement('div');content.className='saved-markdown';content.innerHTML=renderMarkdown(finding.content);card.append(meta,title,content);list.prepend(card)}
async function checkStatus(){const box=$('connectionStatus');if(!box)return;try{const r=await fetch(`${window.RM_API}/status`);const d=await r.json();const pineconeState=d.pinecone_configured?`Connected${d.pinecone_index?` · ${escapeHtml(d.pinecone_index)}`:''}`:'Not connected';const pineconeError=d.pinecone_error?`<div class="note-box mt-2"><b>Pinecone:</b> ${escapeHtml(d.pinecone_error)}<br>Uploads remain available in local mode, and semantic search uses the local keyword fallback.</div>`:'';box.innerHTML=`Gemini API: <b>${d.gemini_configured?'Configured':'Not configured'}</b><br>Pinecone: <b>${pineconeState}</b><br>Documents in library: <b>${d.documents}</b>${pineconeError}<br><small class="text-muted">Without API credentials, upload and local keyword search can still be tested. AI generation requires Gemini; vector search requires Pinecone.</small>`}catch(e){box.textContent='Could not check service status.'}}
