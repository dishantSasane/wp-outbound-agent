import {seed} from './data.js';
// Demo adapter: no messages, uploads, invitations or publications leave this browser.
const key='breakpoint-property-desk-v1';
let state;try { state=JSON.parse(localStorage.getItem(key)) || structuredClone(seed); } catch { state=structuredClone(seed); }
export const service={mode:'demo',get:()=>state,save(){try{localStorage.setItem(key,JSON.stringify(state));}catch{}},reset(){state=structuredClone(seed);this.save();return state;}, async sendMessage(id,text){if(!state.handled[id])throw Error('Take over this conversation first.'); const message={text,at:new Date().toLocaleTimeString('en-IN',{hour:'2-digit',minute:'2-digit'}),by:'You'}; (state.chats[id] ||= []).push(message);this.save();return {accepted:true,demo:true,message};},async takeOver(id){state.handled[id]=true;this.save();return {owner:'human',demo:true};},async returnToAssistant(id){state.handled[id]=false;this.save();return {owner:'assistant',demo:true};}};
