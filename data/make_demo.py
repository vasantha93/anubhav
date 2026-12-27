"""Writes demo_stories.json. All stories are INVENTED for the demo; replace with real, consented interviews."""
import json, pathlib
T = [  # (mentor available, text)
(1,"I started a tiffin service near the new bus stand with a 35,000 MUDRA loan. At first I sold 50 meals a day. I charged 60 for a meal and it cost me 42. Then two more tiffin shops opened. I kept cooking the same amount and threw food away. My rent went from 5,000 to 7,500. I closed after 11 months. My advice is to cook only for orders you already have."),
(1,"நான் ஃபேர்லேண்ட்ஸ் பகுதியில் டிபன் கடை ஆரம்பித்தேன். மகளிர் குழு கடன் 30,000 ரூபாய் வாங்கினேன். வாடகை 4,000 ரூபாய். தினமும் 55 சாப்பாடு கொடுக்கிறேன். சாப்பாடு விலை 65 ரூபாய். 3 வருடமாக கடை இன்னும் நடக்கிறது. என் அறிவுரை: முந்தைய நாளே ஆர்டர் வாங்கிக் கொள்ளுங்கள்."),
(1,"I run a mess in Hasthampatti for college students. I started with 45,000 from my savings. Rent is 5,500. I sell 70 meals a day. I charge 60 and each meal costs me 38. It is still running after 4 years. My advice is to take monthly payment in advance."),
(0,"I opened a tiffin shop at the new bus stand. I invested 60,000 of my own money. Rent was 8,000. There was too much competition from hotels. I shut down after 7 months. The lesson is to count the shops nearby before paying any advance."),
(0,"புதிய பேருந்து நிலையம் அருகில் டிபன் கடை வைத்தேன். 40,000 ரூபாய் வட்டிக்கு கடன் வாங்கி தொடங்கினேன். வாடகை 6,000 ரூபாய். உணவு நிறைய மீந்து வீணானது. 8 மாதத்தில் கடையை மூடிவிட்டேன். பாடம்: வட்டிக்காரரிடம் கடன் வாங்காதீர்கள்."),
(1,"I cook tiffin at home in Ammapet and deliver to offices. I started with 15,000 savings. I sell 35 meals a day. I charge 55 and it costs me 34. It is still running after 2 years. My advice is to begin from home and rent a place only when orders are steady."),
(0,"I started a food stall in Suramangalam with a loan of 50,000. Rent was 4,500. Customers bought on credit and did not pay. I closed after 10 months. My advice is to take cash or UPI the same day."),
(0,"சூரமங்கலம் ரயில் நிலையம் பக்கம் இட்லி கடை நடத்துகிறேன். சேமிப்பு 25,000 ரூபாய் முதலீடு செய்தேன். வாடகை 3,500 ரூபாய். தினமும் 60 சாப்பாடு விற்கிறேன். 5 வருடமாக கடை இன்னும் நடக்கிறது. என் அறிவுரை: காலை நேரத்தில் மட்டும் திறந்தால் செலவு குறையும்."),
(1,"I run a tiffin centre in Fairlands near a hospital. I started with 40,000 MUDRA loan. Rent went from 4,000 to 4,800. I sell 65 meals a day. I charge 70 and it costs me 45. It is still running after 3 years. My advice is to keep a small menu."),
(0,"I had a mess for hostel students in Fairlands. I invested 55,000. Rent was 5,000. During exam leave and holidays nobody came. I closed after 14 months. My advice is to keep office customers also, not only students."),
(0,"I started a catering kitchen in Gugai with 80,000 loan. Rent was 6,500. Vegetable prices went up and I did not raise my price. I closed after 12 months. The lesson is to check the cost of one meal every month."),
(0,"அஸ்தம்பட்டி பகுதியில் சாப்பாடு கடை. 35,000 ரூபாய் சேமிப்பில் ஆரம்பித்தேன். வாடகை 5,000 ரூபாய். தினமும் 50 சாப்பாடு போகிறது. 2 வருடமாக கடை இன்னும் நடக்கிறது."),
(0,"I began a tiffin service in Shevapet with 20,000 savings. Rent was 3,000. I sold 40 meals a day. I charged 50 and it cost me 36. It is still running after 18 months. My advice is to buy rice and oil with two other shops to get a better rate."),
(0,"I opened a dosa stall in Alagapuram with 30,000. Rent was 4,200. I made too much batter and it was wasted. I closed after 6 months. My advice is to make less and say sold out."),
(1,"I started tailoring at home in Ammapet with 18,000 savings for one sewing machine. I stitch 5 blouses a day. I charge 180 and it costs me 60. It is still running after 4 years. My advice is to give a delivery date you can really keep."),
(1,"I opened a tailoring shop in Shevapet with 45,000 MUDRA loan. Rent was 4,000. I stitch 8 blouses a day. I charge 200 and it costs me 75. It is still running after 3 years. My advice is to sit near a cloth shop."),
(0,"ஃபேர்லேண்ட்ஸ் பகுதியில் தையல் கடை வைத்தேன். 70,000 ரூபாய் கடன் வாங்கினேன். வாடகை 7,000 ரூபாய். வாடகையை உயர்த்தினார்கள். 9 மாதத்தில் கடையை மூடிவிட்டேன். என் அறிவுரை: வாடகை ஒப்பந்தத்தை எழுதி வாங்குங்கள்."),
(0,"I ran a tailor shop in Suramangalam. I invested 50,000. Rent was 5,000. Work was late and I delivered late before Diwali, so customers left. I closed after 13 months. My advice is to stop taking orders ten days before a festival."),
(0,"அம்மாபேட்டையில் தையல் தொழில் செய்கிறேன். மகளிர் குழு கடன் 25,000 ரூபாய். வாடகை 2,500 ரூபாய். ஒரு நாளைக்கு 6 பிளவுஸ் தைக்கிறேன். 5 வருடமாக கடை இன்னும் நடக்கிறது. என் அறிவுரை: அளவு நோட்டு ஒன்று வைத்துக் கொள்ளுங்கள்."),
(0,"I started stitching school uniforms in Gugai with 60,000 loan. Rent was 3,500. Schools did not pay for months. I closed after 10 months. My advice is to take half the money before you cut the cloth."),
(0,"I have a small boutique in Hasthampatti. I started with 90,000. Rent is 6,000. I stitch 7 blouses a day. I charge 250 and it costs me 100. It is still running after 2 years. My advice is to post finished work photos every week."),
(0,"I opened a tailoring shop in Gugai with 22,000 savings. Rent was 2,800. I stitch 5 blouses a day. It is still running after 6 years. My advice is to do alterations also, they bring people in daily."),
(0,"I started a mobile repair shop near the new bus stand with 80,000 loan. I bought spare parts on credit. The rent went up to 9,000. I closed after 12 months. My advice is to pay cash for parts."),
(0,"I run a mobile repair shop in Hasthampatti. I started with 50,000 savings. Rent was 4,500. I repair 6 phones a day. It is still running after 3 years. My advice is to give a written bill for every phone."),
]
out=[{"mentor":m,"text":t} for m,t in T]
# More businesses, two stories each: one still running (offers calls), one closed. "business|story", also INVENTED.
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from anubhav.extract import extract
for line in pathlib.Path(__file__).with_name("more_stories.txt").read_text(encoding="utf-8").splitlines():
    want, text = line.split("|", 1)
    r = {k: v["value"] for k, v in extract(text).items()}
    miss = [k for k in ("area", "capital", "outcome", "months", "lesson") if k not in r and not (want == "daycare" and k == "price")]
    if r.get("sector") != want or miss or (r["outcome"] == "closed" and not r.get("reasons")): print("CHECK", want, "->", r.get("sector"), miss, r.get("outcome"), r.get("reasons"))
    out.append({"mentor": int(r.get("outcome") == "running"), "text": text})
pathlib.Path(__file__).with_name("demo_stories.json").write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding="utf-8")
print(len(out))
