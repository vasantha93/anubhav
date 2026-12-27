import { Link, useLocation } from "react-router-dom";
import { useApp, useTitle } from "../core.jsx";
import { PageHead } from "../components/bits.jsx";
import { ShopFront } from "../components/Town.jsx";

export const DOCS = {
  how: ["How Anubhav decides", "அனுபவ் எப்படி முடிவெடுக்கிறது", [
    ["It starts with nearby stories", "அருகிலுள்ள அனுபவங்களில் தொடங்குகிறது", "It looks for the same business in your area. If there are fewer than three stories, it looks across Salem and tells you so.", "உங்கள் பகுதியில் இதே தொழிலைத் தேடும். மூன்றுக்கும் குறைவாக இருந்தால் சேலம் முழுவதும் தேடும், அதைச் சொல்லவும் செய்யும்."],
    ["It shows its proof", "ஆதாரத்தைக் காட்டுகிறது", "Every fact keeps the exact words it came from. You can open the stories and the math behind any answer.", "ஒவ்வொரு விவரத்துக்கும் அது சொல்லப்பட்ட வார்த்தைகள் உண்டு. அனுபவங்களையும் கணக்கையும் திறந்து பார்க்கலாம்."],
    ["It doubts odd numbers", "விசித்திரமான எண்களைக் கேள்வி கேட்கிறது", "Voice typing can turn ₹4,000 into ₹40,000. Anubhav compares amounts with what is usual and asks before it saves. It does not catch every slip, so read numbers back yourself.", "குரல் தட்டச்சில் ₹4,000 சில நேரம் ₹40,000 ஆகும். வழக்கமான தொகையுடன் ஒப்பிட்டுக் கேட்கும். எல்லாப் பிழைகளையும் பிடிக்காது, நீங்களும் சரிபாருங்கள்."],
    ["How it understands a question", "கேள்வியை எப்படிப் புரிந்துகொள்கிறது", "A language model that runs on our own computer works out what you are asking, in Tamil, English or a mix. It only picks the topic. Written answers were prepared beforehand and every amount is calculated. When it is not sure, it shows the closest questions and lets you choose.", "எங்கள் சொந்தக் கணினியில் இயங்கும் மொழி மாதிரி, தமிழ், ஆங்கிலம் அல்லது கலந்து கேட்டாலும் கேள்வியைப் புரிந்துகொள்ளும். அது தலைப்பை மட்டுமே தேர்வு செய்யும். பதில்கள் முன்பே எழுதப்பட்டவை, தொகைகள் கணக்கிடப்படுபவை. உறுதியாகத் தெரியாவிட்டால் நெருக்கமான கேள்விகளைக் காட்டும்."],
    ["Where the numbers come from", "எண்கள் எங்கிருந்து வருகின்றன", "Your own figures come first, then the stories. For a business with few stories it uses rough planning figures written for this prototype. They are not survey data, and the answer says so.", "முதலில் உங்கள் எண்கள், பிறகு அனுபவங்கள். அனுபவம் குறைவான தொழிலுக்கு இந்த மாதிரிக்காக எழுதிய தோராயமான எண்களைப் பயன்படுத்தும். அவை கணக்கெடுப்பு அல்ல; பதிலில் அப்படியே சொல்லும்."],
    ["It does not promise", "உறுதி அளிப்பதில்லை", "Stories are warnings, not odds. Banks decide loans and offices decide registrations. Check scheme rules before you apply.", "அனுபவங்கள் எச்சரிக்கை மட்டுமே. கடன் வங்கியின் முடிவு, பதிவு அலுவலகத்தின் முடிவு. விண்ணப்பிக்கும் முன் விதிகளைச் சரிபாருங்கள்."]]],
  privacy: ["Privacy", "தனியுரிமை", [
    ["What we keep", "எதை வைத்திருக்கிறோம்", "Your name, your answers, your accounts and your chat. Your mobile number is stored only as a scrambled code and its last two digits.", "உங்கள் பெயர், பதில்கள், கணக்கு, உரையாடல். மொபைல் எண் மறைகுறியாகவும் கடைசி இரண்டு இலக்கங்களாகவும் மட்டுமே."],
    ["What others can see", "மற்றவர்கள் எதைப் பார்க்கலாம்", "Nothing, unless you share a story or open a menu page. A shared story is read by our team first, and appears without your name.", "எதுவும் இல்லை, நீங்கள் அனுபவம் பகிர்ந்தால் அல்லது மெனு திறந்தால் தவிர. பகிர்ந்த அனுபவத்தைக் குழு முதலில் படிக்கும். பெயர் இருக்காது."],
    ["Voice", "குரல்", "When you use the microphone, your browser's own speech service turns voice into text and may send audio to its maker. We never receive the audio.", "மைக் பயன்படுத்தும்போது உங்கள் உலாவியின் சேவை குரலை எழுத்தாக்கும். ஒலி அந்த நிறுவனத்துக்குச் செல்லலாம். எங்களுக்கு வராது."],
    ["Documents", "ஆவணங்கள்", "Never type your Aadhaar or bank number here. Show them only at the service centre.", "ஆதார் அல்லது வங்கி எண்ணை இங்கே எழுத வேண்டாம். சேவை மையத்தில் மட்டும் காட்டுங்கள்."],
    ["Deleting", "அழித்தல்", "Delete your account from Profile. Your accounts and chat go at once. Stories already published stay, with no link to you.", "சுயவிவரப் பக்கத்தில் கணக்கை அழிக்கலாம். வெளியான அனுபவங்கள் உங்கள் தொடர்பு இல்லாமல் இருக்கும்."]]],
  help: ["Help", "உதவி", [
    ["The microphone does nothing", "மைக் வேலை செய்யவில்லை", "Use Chrome or Edge, and choose Allow when the browser asks for the microphone. You can always type instead.", "Chrome அல்லது Edge பயன்படுத்துங்கள். மைக் அனுமதி கேட்டால் Allow கொடுங்கள். எழுதவும் செய்யலாம்."],
    ["I saved a wrong amount", "தவறான தொகையைச் சேர்த்துவிட்டேன்", "On Daily accounts, choose Remove the last one. Or say \"undo\" in Talk.", "தினசரி கணக்கில் கடைசியை நீக்கு என்பதைத் தொடுங்கள். அல்லது பேசும் பக்கத்தில் \"undo\" என்று சொல்லுங்கள்."],
    ["I forgot my password", "கடவுச்சொல் மறந்துவிட்டது", "Choose Forgot password on the log in page and enter your recovery code.", "உள்நுழைவுப் பக்கத்தில் கடவுச்சொல் மறந்தது என்பதைத் தேர்ந்து மீட்புக் குறியீட்டை இடுங்கள்."],
    ["My business is not listed", "என் தொழில் பட்டியலில் இல்லை", "Type its name in Talk anyway. Anubhav works out your target from your own price and cost, and helps with areas, money and registration. It has no stories for that business, so it won't guess how others did.", "பேசும் பக்கத்தில் அதன் பெயரைச் சொல்லுங்கள். உங்கள் விலையையும் செலவையும் வைத்து இலக்கைக் கணக்கிடும். இடம், பணம், பதிவு ஆகியவற்றுக்கும் உதவும். அந்தத் தொழிலுக்கு அனுபவங்கள் இல்லாததால் மற்றவர்களைப் பற்றி ஊகிக்காது."],
    ["Can I use it for a real loan?", "உண்மையான கடனுக்குப் பயன்படுத்தலாமா?", "The accounts you record are yours and the loan file shows them. Typical figures still come from invented stories, so use your own quotes for a bank.", "நீங்கள் பதிவு செய்த கணக்கு உங்களுடையது. ஆனால் வழக்கமான தொகைகள் சோதனை அனுபவங்களிலிருந்து வருகின்றன. வங்கிக்கு உங்கள் சொந்த விலைப்பட்டியலைக் கொடுங்கள்."]]],
};
export function DocPage({ id }) {
  const { t } = useApp(), d = DOCS[id];
  useTitle(t(d[0], d[1]));
  return <article className="doc"><PageHead tone={{ how: "gold", help: "sage", privacy: "peach" }[id]} art={{ how: "talk", help: "bench", privacy: "stitch" }[id]} title={t(d[0], d[1])} />{d[2].map(([a, b, c, e], i) => id === "help" ? <details key={i} name="help" open={!i}><summary>{t(a, b)}</summary><p>{t(c, e)}</p></details> : <section key={i}><h2>{t(a, b)}</h2><p>{t(c, e)}</p></section>)}
    <nav className="docNav" aria-label={t("More help", "மேலும் உதவி")}>{["how", "help", "privacy"].filter(x => x !== id).map(x => <Link key={x} to={"/" + x}>{t(DOCS[x][0], DOCS[x][1])}</Link>)}</nav></article>;
}
export function Missing() {
  const { t } = useApp(), { pathname } = useLocation();
  return <div className="missing"><ShopFront open={false} sign="404" /><h1>{t("Nothing at this address", "இந்த முகவரியில் எதுவும் இல்லை")}</h1><p>{t(`There is no page at ${pathname}.`, `${pathname} என்ற பக்கம் இல்லை.`)}</p><Link className="btn gold" to="/">{t("Go to the start", "முகப்புக்குச் செல்")}</Link></div>;
}
