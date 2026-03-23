import re
import codecs

file_path = r'c:\Users\oechouiyab\Desktop\agentic_roi_simulator-main\LLM-Agent-SAV\frontend\src\components\TicketForm.jsx'
with codecs.open(file_path, 'r', 'utf-8') as f:
    content = f.read()

# ADD PARSER
parser_code = """
const VEHICLE_BRANDS = [
  'Abarth','Alfa Romeo','Chrysler','Citroën','Citroen','Dodge','DS','Fiat','Jeep',
  'Lancia','Maserati','Opel','Peugeot','Ram','Vauxhall'
];
const SORTED_BRANDS = [...VEHICLE_BRANDS].sort((a, b) => b.length - a.length);

function parseMessage(text) {
  const result = { vin: '', model: '', mileage: '', category: '', language: '' };
  if (!text) return result;

  if (/\\b(bonjour|merci|problème|voiture|moteur|batterie|km|garantie)\\b/i.test(text)) result.language = 'fr';
  else if (/\\b(hola|gracias|problema|coche|motor)\\b/i.test(text)) result.language = 'es';
  else if (/\\b(ciao|grazie|macchina|motore)\\b/i.test(text)) result.language = 'it';
  else if (/\\b(hallo|danke|auto|motor)\\b/i.test(text)) result.language = 'de';
  else if (/\\b(hello|thanks|issue|car|engine|battery|started)\\b/i.test(text)) result.language = 'en';

  const lower = text.toLowerCase();
  if (/(warranty|garantie|covered|dealership)/.test(lower)) result.category = 'warranty';
  else if (/(breakdown|start|battery|engine|transmission|not working|error|dashboard)/.test(lower)) result.category = 'breakdown';
  else if (/(service|oil|maintenance|brakes|pad|filter)/.test(lower)) result.category = 'maintenance';
  else if (/(recall|rappel|safety)/.test(lower)) result.category = 'recall';
  else if (/(invoice|billing|facture|pay)/.test(lower)) result.category = 'billing';
  else if (/(navigation|bluetooth|screen|software|app|infotainment)/.test(lower)) result.category = 'software';

  const vinKeyword = text.match(/(?:VIN|vin|Vin)[\\s:=\\-#]+([A-HJ-NPR-Z0-9]{8,17})/i);
  if (vinKeyword) result.vin = vinKeyword[1].toUpperCase();
  else {
    const vinLoose = text.match(/(?:VIN|vin)[\\s:=\\-]*([A-Z0-9]{10,17})/i);
    if (vinLoose) result.vin = vinLoose[1].toUpperCase();
    else {
      const bare = text.match(/\\b([A-HJ-NPR-Z0-9]{17})\\b/i);
      if (bare) result.vin = bare[1].toUpperCase();
    }
  }

  for (const brand of SORTED_BRANDS) {
    const escaped = brand.replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&');
    const re = new RegExp(`\\\\b(${escaped}(?:\\\\s+[A-Za-z0-9]+){0,3})`, 'i');
    const m = text.match(re);
    if (m) {
      let modelStr = m[1].trim();
      const stopWords = ['has','have','is','was','the','my','a','an','and','that','which','wont','avec','et','qui'];
      const parts = modelStr.split(/\\s+/);
      const clean = [];
      for (const p of parts) {
        if (stopWords.includes(p.toLowerCase())) break;
        clean.push(p);
      }
      result.model = clean.join(' ');
      break;
    }
  }

  const mil = text.match(/(\\d[\\d,\\.]+)\\s*(km|kilometer|kilometres|miles|mile|mi)\\b/i);
  if (mil) result.mileage = String(parseInt(mil[1].replace(/[,\\.]/g, ''), 10));

  return result;
}

"""

# Insert parser
content = content.replace("export default function TicketForm", parser_code + "\nexport default function TicketForm")

# Update states
old_states = """  const [category, setCategory] = useState('');
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [charCount, setCharCount] = useState(0);
  const [submitted, setSubmitted] = useState(false);

  function handleMessageChange(e) {
    setMessage(e.target.value);
    setCharCount(e.target.value.length);
  }"""

new_states = """  const [category, setCategory] = useState('');
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [charCount, setCharCount] = useState(0);
  const [submitted, setSubmitted] = useState(false);
  const [imageFile, setImageFile] = useState(null);
  const [autoFields, setAutoFields] = useState({ vin: false, model: false, mileage: false, language: false, category: false });

  function handleMessageChange(e) {
    const msg = e.target.value;
    setMessage(msg);
    setCharCount(msg.length);
    
    const parsed = parseMessage(msg);
    if (parsed.vin && (!vin || autoFields.vin)) { setVin(parsed.vin); setAutoFields(f=>({...f, vin: true})); }
    if (parsed.model && (!model || autoFields.model)) { setModel(parsed.model); setAutoFields(f=>({...f, model: true})); }
    if (parsed.mileage && (!mileage || autoFields.mileage)) { setMileage(parsed.mileage); setAutoFields(f=>({...f, mileage: true})); }
    if (parsed.language && (!language || autoFields.language)) { setLanguage(parsed.language); setAutoFields(f=>({...f, language: true})); }
    if (parsed.category && (!category || autoFields.category)) { setCategory(parsed.category); setAutoFields(f=>({...f, category: true})); }
  }"""

content = content.replace(old_states, new_states)

# Fix onChange manually to remove auto fields if user edits
for f in ["vin", "model", "mileage", "language", "category"]:
    content = content.replace(
        f"onChange={{e => set{f.capitalize()}(e.target.value)}}",
        f"onChange={{e => {{ set{f.capitalize()}(e.target.value); setAutoFields(af=>({{...af, {f}: false}})); }}}}"
    )

# Change payload
content = content.replace("if (category) payload.category = category;", "if (category) payload.category = category;\\n    if (imageFile) payload.image = imageFile.name;")
content = content.replace("setCategory('');", "setCategory('');\\n      setImageFile(null);")


# Find textarea wrapper
textarea_html = """          <div className="textarea-wrapper">
            <textarea
              id="customer-message"
              className="message-textarea"
              placeholder="Describe your vehicle issue in detail… (minimum 10 characters)"
              value={message}
              onChange={handleMessageChange}
              rows={7}
              required
              minLength={10}
            />
            <span className={`char-count ${charCount < 10 && charCount > 0 ? 'char-count--warn' : ''}`}>
              {charCount} chars
            </span>
          </div>"""

file_upload_html = """          <div className="textarea-wrapper">
            <textarea
              id="customer-message"
              className="message-textarea"
              placeholder="Describe your vehicle issue in detail… (minimum 10 characters)"
              value={message}
              onChange={handleMessageChange}
              rows={7}
              required
              minLength={10}
            />
            <span className={`char-count ${charCount < 10 && charCount > 0 ? 'char-count--warn' : ''}`}>
              {charCount} chars
            </span>
          </div>
          
          <div className="attachment-row" style={{ marginTop: '12px', display: 'flex', alignItems: 'center', fontSize: '0.9rem' }}>
            {imageFile ? (
              <div style={{ display: 'flex', alignItems: 'center', color: '#002F6C', fontWeight: '500' }}>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '6px' }}>
                  <path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/>
                </svg>
                <label htmlFor="ticket-image-upload" style={{ cursor: 'pointer', display: 'flex', alignItems: 'center' }}>Change Image <span style={{ margin: '0 8px', color: '#64748b', fontWeight: 'normal' }}>{imageFile.name}</span></label>
                <button type="button" onClick={() => setImageFile(null)} style={{ background: 'none', border: 'none', color: '#ef4444', cursor: 'pointer', display: 'flex', padding: '2px' }}>
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
                </button>
              </div>
            ) : (
              <div style={{ display: 'flex', alignItems: 'center', color: '#002F6C', fontWeight: '500' }}>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '6px' }}>
                  <path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/>
                </svg>
                <label htmlFor="ticket-image-upload" style={{ cursor: 'pointer' }}>Attach Image</label>
              </div>
            )}
            <input 
              id="ticket-image-upload" 
              type="file" 
              accept="image/*" 
              style={{ display: 'none' }} 
              onChange={e => {
                if (e.target.files && e.target.files[0]) {
                  setImageFile(e.target.files[0]);
                }
                e.target.value = null;
              }} 
            />
          </div>"""

content = content.replace(textarea_html, file_upload_html)

# Now for the bottom fields
old_cat = """            <div className="field-group">
              <label className="field-label" htmlFor="category-select">Category</label>
              <select
                id="category-select"
                className="field-input field-select"
                value={category}
                onChange={e => { setCategory(e.target.value); setAutoFields(af=>({...af, category: false})); }}
              >
                {CATEGORY_OPTIONS.map(c => (
                  <option key={c.value} value={c.value}>{c.label}</option>
                ))}
              </select>
            </div>"""

new_cat = """            <div className="fields-row">
              <div className="field-group field-group--half">
                <label className="field-label" htmlFor="category-select">Category</label>
                <select
                  id="category-select"
                  className="field-input field-select"
                  value={category}
                  onChange={e => { setCategory(e.target.value); setAutoFields(af=>({...af, category: false})); }}
                >
                  {CATEGORY_OPTIONS.map(c => (
                    <option key={c.value} value={c.value}>{c.label}</option>
                  ))}
                </select>
              </div>
              <div className="field-group field-group--half">
                <label className="field-label">Image Detected</label>
                <div className="field-input" style={{ display: 'flex', alignItems: 'center', backgroundColor: '#f8fafc', color: imageFile ? '#166534' : '#64748b', fontWeight: imageFile ? '500' : 'normal' }}>
                  {imageFile ? (
                    <><span style={{ marginRight: '6px' }}>🖼️</span> Yes, image present</>
                  ) : (
                    <><span style={{ marginRight: '6px', opacity: 0.5 }}>🖼️</span> No image</>
                  )}
                </div>
              </div>
            </div>"""

content = content.replace(old_cat, new_cat)

with codecs.open(file_path, 'w', 'utf-8') as f:
    f.write(content)

print("Modified TicketForm.jsx successfully.")
