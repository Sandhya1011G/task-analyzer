const taskList = [];
let nextLocalId = 1;

function addTaskToLocal(t){
  t.id = t.id || nextLocalId++;
  taskList.push(t);
  renderTaskList();
}

function renderTaskList(){
  const ul = document.getElementById('taskList');
  ul.innerHTML = '';
  taskList.forEach(t=>{
    const li = document.createElement('li');
    li.textContent = `${t.id}: ${t.title} (due: ${t.due_date || 'N/A'}, imp:${t.importance||5}, hrs:${t.estimated_hours||1})`;
    ul.appendChild(li);
  });
}

document.getElementById('addTaskBtn').addEventListener('click', ()=>{
  const title = document.getElementById('title').value || 'Untitled';
  const due_date = document.getElementById('due_date').value;
  const importance = parseInt(document.getElementById('importance').value || 5);
  const estimated_hours = parseInt(document.getElementById('estimated_hours').value || 1);
  const depsStr = document.getElementById('dependencies').value;
  const deps = depsStr ? depsStr.split(',').map(s=>parseInt(s.trim())).filter(x=>!isNaN(x)) : [];
  addTaskToLocal({title, due_date, importance, estimated_hours, dependencies: deps});
  document.getElementById('title').value='';
  document.getElementById('due_date').value='';
  document.getElementById('importance').value='';
  document.getElementById('estimated_hours').value='';
  document.getElementById('dependencies').value='';
});

document.getElementById('analyzeBtn').addEventListener('click', analyzeTasks);
document.getElementById('suggestBtn').addEventListener('click', suggestTasks);

async function analyzeTasks(){
  const bulkJson = document.getElementById('bulkInput').value.trim();
  let tasksToSend = [...taskList];
  if(bulkJson){
    try{
      const parsed = JSON.parse(bulkJson);
      if(Array.isArray(parsed)){
        tasksToSend = parsed;
      } else {
        alert('Bulk JSON must be an array of tasks');
        return;
      }
    } catch(e){
      alert('Invalid JSON in bulk input');
      return;
    }
  }
  if(tasksToSend.length === 0){
    alert('No tasks to analyze.');
    return;
  }
  try {
    const resp = await fetch('/api/tasks/analyze/', {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify(tasksToSend)
    });
    if(!resp.ok){ const txt=await resp.text(); alert('Server error: ' + txt); return; }
    const data = await resp.json();
    let results = data.tasks;
    const strat = document.getElementById('strategy').value;
    if(strat === 'fastest') results.sort((a,b)=>a.estimated_hours - b.estimated_hours);
    else if(strat === 'impact') results.sort((a,b)=>b.importance - a.importance);
    else if(strat === 'deadline') results.sort((a,b)=>new Date(a.due_date) - new Date(b.due_date));
    renderResults(results);
  } catch(err){
    console.error(err);
    alert('Failed to call backend. Is the Django server running?');
  }
}

async function suggestTasks(){
  const bulkJson = document.getElementById('bulkInput').value.trim();
  let tasksToSend = [...taskList];
  if(bulkJson){
    try{
      const parsed = JSON.parse(bulkJson);
      if(Array.isArray(parsed)) tasksToSend = parsed;
      else { alert('Bulk JSON must be an array'); return; }
    } catch(e){ alert('Invalid JSON'); return; }
  }
  if(tasksToSend.length === 0){ alert('No tasks provided'); return; }
  try {
    const resp = await fetch('/api/tasks/suggest/', {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify({tasks: tasksToSend, limit: 3})
    });
    if(!resp.ok){ const txt=await resp.text(); alert('Server error: ' + txt); return; }
    const data = await resp.json();
    renderSuggestions(data.suggestions);
  } catch(err){
    console.error(err);
    alert('Failed to call backend.');
  }
}

function renderResults(results){
  const container = document.getElementById('results');
  container.innerHTML = '';
  results.forEach(r=>{
    const card = document.createElement('div');
    card.className = 'card';
    const score = r.score || 0;
    if(score >= 80) card.classList.add('priority-high');
    else if(score >= 40) card.classList.add('priority-medium');
    else card.classList.add('priority-low');
    card.innerHTML = `<strong>${r.title}</strong> <small> (score: ${Number(score).toFixed(1)})</small>
      <div>Due: ${r.due_date || 'N/A'} | Importance: ${r.importance} | Est hours: ${r.estimated_hours}</div>
      <small>${r.explanation || ''}</small>
      <details><summary>Breakdown</summary><pre>${JSON.stringify(r.breakdown, null, 2)}</pre></details>`;
    container.appendChild(card);
  });
}

function renderSuggestions(list){
  const container = document.getElementById('results');
  container.innerHTML = '<h3>Top Suggestions</h3>';
  list.forEach(s=>{
    const div = document.createElement('div');
    div.className = 'card';
    div.innerHTML = `<strong>${s.title}</strong> <small> (score: ${Number(s.score).toFixed(1)})</small>
      <div>${s.explanation}</div>`;
    container.appendChild(div);
  });
}
