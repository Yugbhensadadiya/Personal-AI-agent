import {observe} from './inbox.mjs'
import make,{useMultiFileAuthState,jidNormalizedUser as norm,fetchLatestBaileysVersion} from '@whiskeysockets/baileys'
import QR from 'qrcode-terminal/vendor/QRCode/index.js'
import pino from 'pino'
import readline from 'node:readline'
import assert from 'node:assert/strict'
const out=x=>console.log(JSON.stringify(x))
function own(k,me){return k.fromMe===true && !!k.remoteJid && [me.id,me.lid].filter(Boolean).map(norm).includes(norm(k.remoteJid)) && /@(s.whatsapp.net|lid)$/.test(k.remoteJid)}
function eligible(m,me,ids){
 const age=Date.now()/1000-Number(m.messageTimestamp)
 return own(m.key,me)&&!!m.key.id&&!ids.has(m.key.id)&&age>=-30&&age<=120
}
function question(text){
 if(/^(hi|hello)[!.]?$/i.test(text))return ''
 const match=text.match(/^(?:(?:hi|hello|hey)[ ,]+)?jarvis\b[ ,:!?.-]*(.*)$/is)
 return match && text.length<=1000 ? match[1].trim():null
}
if(process.argv[2]==='test'){
 assert.equal(question('Hi Jarvis how are you'),'how are you')
 assert.equal(question('Jarvis, check my gmail'),'check my gmail')
 assert.equal(question('Hi'),'')
 assert.equal(question('my private note'),null)
 assert.equal(question('[Jarvis] Hello'),null)

 const msg={key:{fromMe:true,remoteJid:'123@s.whatsapp.net',id:'abc'},messageTimestamp:Date.now()/1000}
 const user={id:'123:1@s.whatsapp.net'}
 assert(eligible(msg,user,new Set()))
 assert(!eligible(msg,user,new Set(['abc'])))
 assert(!eligible({...msg,messageTimestamp:1},user,new Set()))
 console.log('Fresh, repeated and old message checks passed')
 const me={id:'123:1@s.whatsapp.net',lid:'345:1@lid'}
 for(const [fromMe,remoteJid,want] of [[true,'123@s.whatsapp.net',true],[true,'345@lid',true],[false,'123@s.whatsapp.net',false],[true,'456@s.whatsapp.net',false],[true,'123@g.us',false]])assert.equal(own({fromMe,remoteJid},me),want)
 console.log('5 self-chat checks passed');process.exit()
}
const {state,saveCreds}=await useMultiFileAuthState(process.argv[2])
const contactsCollection='critical_unblock_low'
let refresh=process.argv.includes('--refresh-contacts')
if(refresh){
 const lookup=state.keys.get.bind(state.keys)
 state.keys.get=async (type,ids)=>{
  const values=await lookup(type,ids)
  if(refresh&&type==='app-state-sync-version'&&ids.includes(contactsCollection)){
   refresh=false
   const copy={...values};delete copy[contactsCollection];return copy
  }
  return values
 }
}
let socket,pending,tries=0
const seen=new Set()
const {version}=await fetchLatestBaileysVersion()
function start(){
 const s=socket=make({auth:state,version,logger:pino({level:'silent'}),markOnlineOnConnect:false,syncFullHistory:false})
 observe(s,out)
 s.ev.on('creds.update',saveCreds)
 s.ev.on('connection.update',({qr,connection,lastDisconnect})=>{
 if(qr){const q=new QR(-1,1);q.addData(qr);q.make();out({qr:q.modules})}
 if(connection==='open'){
  tries=0;out({status:'linked'})
  if(refresh)s.resyncAppState([contactsCollection],true).catch(()=>out({status:'contact sync unavailable'}))
 }
 if(connection==='close'){out({status:'reconnecting'});pending=null;const c=lastDisconnect?.error?.output?.statusCode;if(c===401||++tries>3){out({status:'disconnected'});process.exit(1)}setTimeout(start,2000)}
 })
 s.ev.on('messages.upsert',({type,messages})=>{
 if(!['notify','append'].includes(type)||s!==socket||!s.user)return
 for(const m of messages){
 if(!eligible(m,s.user,seen))continue
 const text=(m.message?.conversation||m.message?.extendedTextMessage?.text||'').trim()
 const query=question(text);if(query===null||pending)continue
 seen.add(m.key.id);pending=m.key;out({status:'question',query,id:m.key.id})
 }
 })
}
readline.createInterface({input:process.stdin}).on('line',async line=>{
 let a;try{a=JSON.parse(line)}catch{return}
 if(a.type==='local-approved'){
  if(!/^[a-f0-9]{32}$/.test(a.id)||a.expires<Date.now()/1000||!socket.user||!/^[-0-9]+@(g\.us|s\.whatsapp\.net|lid)$/.test(a.jid)||!a.text||a.text.length>1000)return
  try{await socket.sendMessage(a.jid,{text:a.text,linkPreview:null});out({delivery:'sent',id:a.id})}
  catch{out({delivery:'failed',id:a.id})}
  return
 }
 if(!pending||a.id!==pending.id)return
 const k=pending;pending=null
 if(a.approved===true&&typeof a.text==='string'&&a.text.startsWith('[Jarvis] ')&&a.text.length<=1510&&k&&socket.user&&own(k,socket.user)){
 try{await socket.sendMessage(k.remoteJid,{text:a.text});out({status:'sent'})}catch{out({status:'failed'})}
 }
}).on('close',()=>process.exit())
start()
