# Hook library — first 3-5 seconds

Rule: one wrong detail + one unanswered question + one concrete anchor (time, name, sound).
Max 12 words. Never start with a greeting, the channel name, or "aaj hum".

## 7 hook shapes that work for horror

1. **Impossible object** — something is in the wrong state.
   "कुएँ की रस्सी गायब थी, फिर पानी ऊपर कैसे आया?"
2. **Wrong answer from the wrong place**
   "मैंने एक बार खटखटाया, अंदर से दो बार जवाब आया।"
3. **Time out of order**
   "घड़ी रात दिखा रही थी, जबकि बाहर धूप थी।"
4. **A thing that remembers you**
   "बोतल पर मेरा नाम लिखा था, और मैंने वो बोतल आज नहीं भरी।"
5. **Count that does not fit**
   "कमरे में दो चारपाई थीं, और तीन लोग सोए थे।"
6. **The rule already broken**
   "गाँव का नियम था — सूरज ढलने के बाद कुआँ नहीं देखना, और उस शाम मैंने देखा।"
7. **The sound that should not exist**
   "जब आवाज़ आई, तब घर में कोई नहीं था।"

## Hook QA (run before recording)

| Check | Pass |
| --- | --- |
| ≤ 12 words | yes |
| contains a question word or "?" | yes |
| names one concrete detail (time, name, sound, object) | yes |
| no greeting / channel name / "aaj hum" | yes |
| answer is NOT given in the first 30 seconds | yes |

`python -m vidkit check spec.json` enforces the measurable ones automatically.

## Ten hook lines ready to use (rewrite the noun, keep the shape)

1. "रात ठीक बारह बजे दरवाज़ा खुला था, और चाबी मेरे पास थी।"
2. "उस कमरे में आईना था, और आईने में कोई और खड़ा था।"
3. "बस में सिर्फ़ मैं और ड्राइवर था, फिर किसी ने पीछे से नाम लिया।"
4. "माँ ने कहा, दरवाज़ा मत खोलना, और दरवाज़ा अपने आप खुल गया।"
5. "गली में पानी नहीं था, और मेरे पैर गीले थे।"
6. "मैंने नौ नंबर कमरा माँगा, और चौकीदार ने कहा, वो तो आपका ही है।"
7. "रजिस्टर में मेरा नाम लिखा था, और तारीख़ बीस साल पुरानी थी।"
8. "मैंने लाइट जलाई, और कमरा पहले से जल रहा था।"
9. "छत पर कुर्सी खींचने की आवाज़ आई, और छत पर कोई नहीं था।"
10. "उसने मेरा नाम वैसे लिया, जैसे मैं खुद लेता हूँ।"
