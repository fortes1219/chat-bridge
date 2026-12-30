const topic = (text: string) => ({ text, kind: 'topic' } as const)
const condition = (text: string) => ({ text, kind: 'condition' } as const)

export const heldOutQuestions = [
  {
    id: 'foreign-selling',
    label: { 'zh-TW': '事件與官方回應', en: 'Events and responses' },
    parts: {
      'zh-TW': [
        topic('外資'), condition('這幾個月'), '有哪幾次', topic('賣超台股'), condition('創下紀錄'),
        '？', topic('政府和主管機關'), condition('後來'), '做了什麼？',
      ],
      en: [
        'When did ', topic('foreign net selling of Taiwanese stocks'), ' set ', condition('records'),
        ' over the ', condition('past few months'), '? How did ', topic('the government and regulators'), ' respond ',
        condition('afterward'), '?',
      ],
    },
  },
  {
    id: 'ai-debt',
    label: { 'zh-TW': '英文查中文來源', en: 'English to Chinese' },
    parts: {
      'zh-TW': [
        topic('英格蘭銀行'), '、', topic('IMF'), ' 與', topic('聯準會的金融穩定報告'),
        '，', condition('各自'), '怎麼看 ', topic('AI 相關債務'), '？',
      ],
      en: [
        'How did the ', topic('Bank of England'), ', ', topic('IMF'), ' and ', topic('Fed stability report'),
        ' ', condition('each'), ' assess ', topic('AI debt'), '?',
      ],
    },
  },
  {
    id: 'company-comparison',
    label: { 'zh-TW': '多家公司比較', en: 'Company comparison' },
    parts: {
      'zh-TW': [
        topic('微軟、Alphabet、亞馬遜、Meta'), ' ', condition('最近一季'), '的財報，',
        condition('資本支出'), '或', condition('自由現金流'), '各是多少？',
        condition('市場當下怎麼反應'), '？',
      ],
      en: [
        'What did ', topic('Microsoft, Alphabet, Amazon and Meta'), ' report for ', condition('capex'),
        ' or ', condition('free cash flow'), ' ', condition('last quarter'), '? How did markets react ', condition('at the time'), '?',
      ],
    },
  },
  {
    id: 'chip-tariffs',
    label: { 'zh-TW': '跨事件搜尋', en: 'Policy developments' },
    parts: {
      'zh-TW': [
        topic('川普的晶片關稅'), '和', topic('美中關係'), '，', condition('這段時間'),
        '有哪些進展？', topic('台灣官方'), condition('怎麼回應'), '？',
      ],
      en: [
        'How did ', topic('chip tariffs under Trump'), ' and ', topic('US–China relations'),
        ' change ', condition('over this period'), '? How did ', topic('Taiwanese officials'), ' ', condition('respond'), '?',
      ],
    },
  },
  {
    id: 'nvidia-timeline',
    label: { 'zh-TW': '事件時間線', en: 'Company timeline' },
    parts: {
      'zh-TW': [topic('輝達'), condition('這幾個月'), '發生了', condition('哪些大事'), '？'],
      en: ['What were the ', condition('major developments'), ' at ', topic('Nvidia'), ' over the ', condition('past few months'), '?'],
    },
  },
  {
    id: 'bitcoin',
    label: { 'zh-TW': '辨識資料不足', en: 'Missing evidence' },
    parts: {
      'zh-TW': [
        topic('比特幣'), condition('這幾個月'), '的走勢和', topic('這波股市下跌'),
        condition('有什麼關係'), '？',
      ],
      en: [
        'How did ', topic('Bitcoin'), ' move over the ', condition('past few months'), ' relative to the ',
        topic('stock sell-off'), '?',
      ],
    },
  },
  {
    id: 'market-tables',
    label: { 'zh-TW': '英文查行情表', en: 'English price lookup' },
    parts: {
      'zh-TW': [condition('11 月初'), '股市下跌時，', topic('006208'), ' 和', topic('台達電'), condition('各跌了多少'), '？'],
      en: [condition('How much'), ' did ', topic('006208'), ' and ', topic('Delta Electronics'), ' fall in the ', condition('early-November'), ' sell-off?'],
    },
  },
] as const
