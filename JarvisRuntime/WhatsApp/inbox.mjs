import {jidNormalizedUser as norm,normalizeMessageContent} from '@whiskeysockets/baileys'
export function observe(s,out){
 const valid=id=>typeof id==='string'&&/@(g\.us|s\.whatsapp\.net|lid)$/.test(id)
 const emit=(rows,history=false)=>{if(rows.length||history)out({inbox:rows,history})}
 function contact(c){
  return {id:c.id,alt:[c.lid,c.phoneNumber,c.pnJid,c.lidJid].filter(valid),name:c.name||c.subject||c.displayName,notify:c.notify}
 }
 function chat(c,delta=false){return {...contact(c),count:c.unreadCount,delta}}
 function message(m){
  const k=m.key||{},id=k.remoteJid
  if(!valid(id)||k.fromMe||!m.message||!k.id)return
  const raw=m.message
  if(raw.protocolMessage||raw.reactionMessage||raw.senderKeyDistributionMessage&&!raw.conversation&&!raw.extendedTextMessage)return
  const x=normalizeMessageContent(raw)||{}
  if(!Object.keys(x).length)return
  const text=(raw.viewOnceMessage||raw.viewOnceMessageV2||raw.ephemeralMessage||x.messageContextInfo?.expiration||x.extendedTextMessage?.contextInfo?.expiration)?'':(x.conversation||x.extendedTextMessage?.text||x.imageMessage?.caption||x.videoMessage?.caption||'')
  return {id,alt:[k.remoteJidAlt].filter(valid),notify:id.endsWith('@g.us')?undefined:m.pushName,latest:{time:Number(m.messageTimestamp),key:k.id,text:text.slice(0,1200)}}
 }
 const rows=a=>a.filter(Boolean).filter(r=>valid(r.id)&&![s.user?.id,s.user?.lid].filter(Boolean).map(norm).includes(norm(r.id)))
 s.ev.on('messaging-history.set',({chats=[],contacts=[],messages=[]})=>{
  const latest=new Map()
  for(const m of messages){const r=message(m);if(r&&r.latest.time>(latest.get(r.id)?.latest.time||0))latest.set(r.id,r)}
  emit(rows([...contacts.map(contact),...chats.map(c=>chat(c)),...latest.values()]),chats.length>0)
 })
 for(const event of ['contacts.upsert','contacts.update','groups.update','groups.upsert'])s.ev.on(event,a=>emit(rows(a.map(contact))))
 for(const event of ['chats.upsert','chats.update'])s.ev.on(event,a=>emit(rows(a.map(c=>chat(c,event==='chats.update')))))
 s.ev.on('messages.upsert',({messages})=>emit(rows(messages.map(message))))
 s.ev.on('chats.delete',ids=>emit(rows(ids.map(id=>({id,remove:true})))))
 s.ev.on('messages.delete',d=>emit(rows(d.keys?d.keys.map(k=>({id:k.remoteJid,erase:k.id})):[{id:d.jid,remove:true}])))
 s.ev.on('messages.update',a=>emit(rows(a.filter(m=>m.update.message===null).map(m=>({id:m.key.remoteJid,erase:m.key.id})))))
 s.ev.on('connection.update',async ({connection})=>{
  if(connection==='open')try{emit(rows(Object.values(await s.groupFetchAllParticipating()).map(contact)))}catch{}
 })
}
