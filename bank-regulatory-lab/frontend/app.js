"use strict";
const $ = id => document.getElementById(id);
let reports = [], selected = null, busy = false, auditSeq = 0;
const crores = n => (n / 1e7).toLocaleString("en-IN", {minimumFractionDigits:2, maximumFractionDigits:2});
const pct = n => n === null ? "N/A" : n.toFixed(2) + "%";
function node(tag, content, className) {
  const el = document.createElement(tag);
  if (content !== undefined) el.textContent = content;
  if (className) el.className = className;
  return el;
}
async function api(url, method="GET") {
  const r = await fetch(url, {method});
  const data = await r.json();
  if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : "HTTP " + r.status);
  return data;
}
function notice(msg, error=false) { $("notice").textContent=msg; $("notice").className="notice"+(error?" error":""); }
function buttons() {
  $("run").disabled=busy;
  $("approve").disabled=busy || selected?.status!=="DRAFT";
  $("submit").disabled=busy || selected?.status!=="APPROVED";
}
function chart(branches) {
  const container=$("chart"); container.replaceChildren();
  const max=Math.max(1,...branches.flatMap(b=>[b.deposits_inr,b.loans_inr]));
  for(const b of branches) {
    const row=node("div",undefined,"barrow"); row.append(node("span",b.branch_city));
    const bars=node("div",undefined,"bars");
    for(const [k,cls] of [["deposits_inr","deposit"],["loans_inr","loan"]]) {
      const line=node("div",undefined,"barline"), track=node("div",undefined,"bartrack"), bar=node("span",undefined,"bar "+cls);
      bar.style.width=(100*b[k]/max)+"%"; track.append(bar); line.append(track,node("span",crores(b[k]),"barval")); bars.append(line);
    }
    row.append(bars); container.append(row);
  }
}
async function render() {
  const seq=++auditSeq;
  selected=reports.find(r=>r.report_id===$("report-select").value) || reports[0] || null;
  $("empty").hidden=!!selected; $("report-area").hidden=!selected;
  buttons(); if(!selected) return;
  const m=selected.metrics;
  $("deposits").textContent="₹"+crores(m.deposits_inr)+" cr";
  $("loans").textContent="₹"+crores(m.loans_inr)+" cr";
  $("npa").textContent=pct(m.gnpa_pct);
  $("npa-amt").textContent="₹"+crores(m.npa_inr)+" cr · >90 DPD proxy";
  $("cd").textContent=pct(m.credit_deposit_pct);
  $("accounts").textContent=m.account_count+" account snapshots";
  $("report-id").textContent=selected.report_id;
  $("report-state").textContent=selected.status; $("report-state").className="status "+selected.status;
  $("ack").hidden=!selected.acknowledgement;
  $("ack").textContent=selected.acknowledgement ? "Acknowledgement: "+selected.acknowledgement : "";
  $("download").href="/api/reports/"+encodeURIComponent(selected.report_id)+"/download";
  chart(selected.branches);
  $("branch-body").replaceChildren();
  for(const b of selected.branches) {
    const tr=node("tr");
    [b.branch_city+" · "+b.branch_id,b.account_count,crores(b.deposits_inr),crores(b.loans_inr),crores(b.npa_inr),pct(b.gnpa_pct)].forEach(v=>tr.append(node("td",v)));
    $("branch-body").append(tr);
  }
  const idx=["DRAFT","APPROVED","ACCEPTED"].indexOf(selected.status);
  $("steps").replaceChildren();
  ["Validated & generated","Reviewer approved","Mock CIMS accepted"].forEach((label,i)=>{
    const step=node("div",undefined,"step"+(i<=idx?" done":""));
    step.append(node("span",i<=idx?"✓":String(i+1),"circle"),node("span",label)); $("steps").append(step);
  });
  $("audit").replaceChildren(node("p","Loading audit trail…"));
  try {
    const items=await api("/api/reports/"+encodeURIComponent(selected.report_id)+"/audit");
    if(seq!==auditSeq) return;
    $("audit").replaceChildren();
    for(const a of items) {
      const r=node("div",undefined,"auditrow"), left=node("div");
      left.append(node("strong",a.action+" · "+a.actor),node("p",a.detail)); r.append(left,node("time",new Date(a.occurred_at).toLocaleString())); $("audit").append(r);
    }
  } catch(e) { if(seq===auditSeq) $("audit").replaceChildren(node("p",e.message)); }
}
async function refresh() {
  const old=selected?.report_id;
  reports=await api("/api/reports");
  $("report-select").replaceChildren();
  for(const r of reports) {
    const o=node("option",r.report_date+" · "+r.report_id.slice(-8)+" · "+r.status); o.value=r.report_id; $("report-select").append(o);
  }
  if(reports.some(r=>r.report_id===old)) $("report-select").value=old;
  await render();
}
async function action(fn) {
  if(busy) return; busy=true; buttons();
  try { await fn(); await refresh(); } catch(e){notice(e.message,true);} finally {busy=false; buttons();}
}
$("run").addEventListener("click",()=>action(async()=>{ notice("Validating and generating returns…"); const r=await api("/api/pipeline/run","POST"); notice("Pipeline completed: "+r.validated_rows+" validated rows, "+r.report_ids.length+" report versions. Existing versions were preserved."); }));
$("approve").addEventListener("click",()=>action(async()=>{await api("/api/reports/"+encodeURIComponent(selected.report_id)+"/approve","POST"); notice("Return approved. It can now be sent to the local CIMS simulator.");}));
$("submit").addEventListener("click",()=>action(async()=>{await api("/api/reports/"+encodeURIComponent(selected.report_id)+"/submit","POST"); notice("Mock submission accepted. No actual RBI submission took place.");}));
$("report-select").addEventListener("change",render);
refresh().then(()=>{if(reports.length)notice("Reports loaded. Review a return or rerun the pipeline.");}).catch(e=>notice(e.message,true));
