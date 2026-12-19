import { ShieldPlus } from 'lucide-react'

export default function Brand() {
  return (
    <div className="brand-lockup">
      <div className="brand-mark"><ShieldPlus size={21} strokeWidth={2.3} /></div>
      <div>
        <div className="brand-name">ResQ<span>Corridor</span></div>
        <div className="brand-caption">EMERGENCY RESPONSE NETWORK</div>
      </div>
    </div>
  )
}
