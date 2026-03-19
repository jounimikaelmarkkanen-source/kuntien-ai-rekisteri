import { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { friaApi } from '@/lib/api'
import { ChevronLeft, ChevronRight, Send, Info, AlertTriangle, CheckCircle } from 'lucide-react'

// ---------------------------------------------------------------------------
// 7 EU perusoikeuskirja-klusteria
// ---------------------------------------------------------------------------

interface Question {
  id: string
  text: string
  guidance: string
}

interface Category {
  key: string
  name: string
  charterRef: string
  aiActRef: string
  dpiaCoverage: 'none' | 'partial' | 'full'
  questions: Question[]
}

const CATEGORIES: Category[] = [
  {
    key: 'human_dignity',
    name: 'Ihmisarvo',
    charterRef: 'EU Charter Art. 1',
    aiActRef: 'Art. 27(1)(a)',
    dpiaCoverage: 'partial',
    questions: [
      {
        id: 'hd_1',
        text: 'Voiko järjestelmä loukata ihmisarvoa tai kohdella ihmisiä pelkkinä prosessoinnin kohteina?',
        guidance: 'Arvioi automatisoinnin vaikutus ihmisen kohteluun ja autonomiaan',
      },
      {
        id: 'hd_2',
        text: 'Tehdäänkö peruuttamattomia päätöksiä ilman ihmisen harkintaa?',
        guidance: 'Esim. automaattiset hylkäyspäätökset ilman valitusmahdollisuutta',
      },
      {
        id: 'hd_3',
        text: 'Voiko järjestelmä luokitella tai pisteyttää ihmisiä tavalla joka alentaa ihmisarvoa?',
        guidance: 'Sosiaalinen pisteytys, ranking, profilointi',
      },
    ],
  },
  {
    key: 'equality',
    name: 'Yhdenvertaisuus ja syrjimättömyys',
    charterRef: 'EU Charter Art. 20-21, 23, 26',
    aiActRef: 'Art. 27(1)(d)',
    dpiaCoverage: 'partial',
    questions: [
      {
        id: 'eq_1',
        text: 'Onko bias-riski tunnistettu ja analysoitu? Voiko järjestelmä syrjiä suojatun ominaisuuden perusteella?',
        guidance: 'Rotu, etnisyys, sukupuoli, ikä, vammaisuus, uskonto, seksuaalinen suuntautuminen',
      },
      {
        id: 'eq_2',
        text: 'Onko koulutusdatan vinoumat tunnistettu ja korjattu?',
        guidance: 'Historiallinen data voi sisältää rakenteellista syrjintää',
      },
      {
        id: 'eq_3',
        text: 'Onko vaikutukset sukupuolten tasa-arvoon arvioitu (Art. 23)?',
        guidance: 'Sukupuolistereotypiat, eri vaikutukset eri sukupuoliin',
      },
      {
        id: 'eq_4',
        text: 'Onko haavoittuvien ryhmien (lapset, vanhukset, vammaiset) erityistarpeet huomioitu?',
        guidance: 'Art. 26: erityinen suojelu haavoittuville ryhmille',
      },
    ],
  },
  {
    key: 'privacy_data',
    name: 'Yksityisyys ja tietosuoja',
    charterRef: 'EU Charter Art. 7-8',
    aiActRef: 'Art. 27(1)(b)',
    dpiaCoverage: 'full',
    questions: [
      {
        id: 'pd_1',
        text: 'Käsitelläänkö henkilötietoja? Onko käsittelylle laillinen peruste (GDPR Art. 6)?',
        guidance: 'Jos DPIA on tehty, tämä on jo katettu',
      },
      {
        id: 'pd_2',
        text: 'Käsitelläänkö erityisiä henkilötietoryhmiä (terveys, uskonto, politiikka)?',
        guidance: 'GDPR Art. 9 erityiset kategoriat',
      },
      {
        id: 'pd_3',
        text: 'Noudatetaanko tietojen minimointiperiaatetta?',
        guidance: 'Kerätään vain välttämätön tieto',
      },
      {
        id: 'pd_4',
        text: 'Onko rekisteröidyn oikeudet (pääsy, oikaisu, poisto) toteutettu?',
        guidance: 'GDPR Art. 15-22',
      },
    ],
  },
  {
    key: 'freedoms',
    name: 'Vapausoikeudet',
    charterRef: 'EU Charter Art. 11-12, 16',
    aiActRef: 'Art. 27(1)(d)',
    dpiaCoverage: 'none',
    questions: [
      {
        id: 'fr_1',
        text: 'Rajoittaako järjestelmä sananvapautta tai tiedonvälityksen vapautta?',
        guidance: 'Sisällön moderointi, suodatus, sensurointi',
      },
      {
        id: 'fr_2',
        text: 'Vaikuttaako järjestelmä kokoontumis- tai yhdistymisvapauteen?',
        guidance: 'Sosiaalisen median analysointi, mielenosoitusten monitorointi',
      },
      {
        id: 'fr_3',
        text: 'Rajoittaako järjestelmä elinkeinovapautta tai ammatinharjoittamisen vapautta?',
        guidance: 'Automaattinen pääsyn epääminen ammattiin tai palveluun',
      },
    ],
  },
  {
    key: 'justice',
    name: 'Oikeusturva ja hyvä hallinto',
    charterRef: 'EU Charter Art. 41, 47',
    aiActRef: 'Art. 27(1)(e)',
    dpiaCoverage: 'partial',
    questions: [
      {
        id: 'ju_1',
        text: 'Voiko päätöksen kohde riitauttaa järjestelmän tuottaman päätöksen tai suosituksen?',
        guidance: 'Muutoksenhaku, oikaisuvaatimus, valitus',
      },
      {
        id: 'ju_2',
        text: 'Selitetäänkö käyttäjille ymmärrettävästi miten järjestelmä tekee päätöksiä?',
        guidance: 'Perustelujen saatavuus, läpinäkyvyys, selitettävyys',
      },
      {
        id: 'ju_3',
        text: 'Onko olemassa menettely ihmisen tekemälle uudelleenarvioinnille?',
        guidance: 'Art. 14: ihmisvalvonta, Art. 26(2): deployer varmistaa',
      },
      {
        id: 'ju_4',
        text: 'Täyttääkö järjestelmä hallintolain (434/2003) vaatimukset hyvästä hallinnosta?',
        guidance: 'Päätösten perusteleminen, kuuleminen, puolueettomuus',
      },
    ],
  },
  {
    key: 'solidarity',
    name: 'Solidaarisuus ja sosiaalioikeudet',
    charterRef: 'EU Charter Art. 27-38',
    aiActRef: 'Art. 27(1)(f)',
    dpiaCoverage: 'none',
    questions: [
      {
        id: 'so_1',
        text: 'Vaikuttaako järjestelmä työntekijöiden oikeuksiin, työsuhdeturvaan tai työoloihin?',
        guidance: 'Automaattinen suorituksen arviointi, irtisanomispäätökset',
      },
      {
        id: 'so_2',
        text: 'Voiko järjestelmä estää tai rajoittaa pääsyä sosiaaliturvaan tai julkisiin palveluihin?',
        guidance: 'Etuuspäätökset, palveluohjaus, priorisointi',
      },
      {
        id: 'so_3',
        text: 'Onko järjestelmän ympäristövaikutukset arvioitu (energiankulutus, hiilijalanjälki)?',
        guidance: 'Suurten mallien laskentaresurssit ja energiankulutus',
      },
    ],
  },
  {
    key: 'democracy',
    name: 'Demokratia ja osallistuminen',
    charterRef: 'EU Charter Art. 39-40',
    aiActRef: 'Art. 27(1)(d)',
    dpiaCoverage: 'none',
    questions: [
      {
        id: 'de_1',
        text: 'Vaikuttaako järjestelmä demokraattiseen päätöksentekoon tai vaaliprosesseihin?',
        guidance: 'Poliittinen profilointi, äänestäjien manipulointi',
      },
      {
        id: 'de_2',
        text: 'Heikentääkö järjestelmä julkista luottamusta hallintoon?',
        guidance: 'Läpinäkyvyys, vastuullisuus, kansalaisten osallistumismahdollisuudet',
      },
      {
        id: 'de_3',
        text: 'Onko kansalaisille tarjottu mahdollisuus osallistua järjestelmän käyttöä koskevaan päätöksentekoon?',
        guidance: 'Osallistava suunnittelu, kansalaiskuulemiset',
      },
    ],
  },
]

// ---------------------------------------------------------------------------
// Tyypit
// ---------------------------------------------------------------------------

interface QuestionScore {
  likelihood: number  // 1-3
  severity: number    // 1-3
}

interface Mitigation {
  risk_ref: string
  technical: string
  organizational: string
  procedural: string
  monitoring: string
}

// ---------------------------------------------------------------------------
// Apufunktiot
// ---------------------------------------------------------------------------

function combinedScore(s: QuestionScore): number {
  return s.likelihood * s.severity  // 1-9
}

function combinedRisk(score: number): { label: string; color: string; key: string } {
  if (score <= 2) return { label: 'Hyväksyttävä', color: 'text-green-700 bg-green-50 border-green-200', key: 'risk.acceptable' }
  if (score <= 4) return { label: 'Vaatii huomiota', color: 'text-yellow-700 bg-yellow-50 border-yellow-200', key: 'risk.attention_needed' }
  if (score <= 6) return { label: 'Huolestuttava', color: 'text-orange-700 bg-orange-50 border-orange-200', key: 'risk.concerning' }
  return { label: 'Kriittinen', color: 'text-red-700 bg-red-50 border-red-200', key: 'risk.critical' }
}

function categoryAvg(catKey: string, answers: Record<string, QuestionScore>): { avg: number; filled: number; total: number } {
  const cat = CATEGORIES.find((c) => c.key === catKey)
  if (!cat) return { avg: 0, filled: 0, total: 0 }
  const scores = cat.questions
    .map((q) => answers[q.id])
    .filter((s): s is QuestionScore => s !== undefined)
  const total = cat.questions.length
  const filled = scores.length
  const avg = filled > 0 ? scores.reduce((a, s) => a + combinedScore(s), 0) / filled : 0
  return { avg, filled, total }
}

function overallAvg(answers: Record<string, QuestionScore>): number {
  const scores = CATEGORIES.flatMap((cat) =>
    cat.questions.map((q) => answers[q.id]).filter((s): s is QuestionScore => s !== undefined)
  )
  if (scores.length === 0) return 0
  return scores.reduce((a, s) => a + combinedScore(s), 0) / scores.length
}

// ---------------------------------------------------------------------------
// Komponentit
// ---------------------------------------------------------------------------

function DpiaBadge({ coverage, t }: { coverage: string; t: (key: string) => string }) {
  if (coverage === 'none') return null
  const full = coverage === 'full'
  return (
    <span className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-xs font-medium ${full ? 'bg-blue-100 text-blue-700' : 'bg-sky-50 text-sky-700'}`}>
      {full ? t('fria.covered_by_dpia') : t('fria.partially_in_dpia')}
    </span>
  )
}

function LikelihoodSeverityPicker({
  questionId,
  value,
  onChange,
  t,
}: {
  questionId: string
  value: QuestionScore | undefined
  onChange: (id: string, score: QuestionScore) => void
  t: (key: string) => string
}) {
  const likelihood = value?.likelihood ?? 0
  const severity = value?.severity ?? 0
  const score = likelihood > 0 && severity > 0 ? likelihood * severity : null

  const likelihoods = [
    { v: 1, label: t('fria.low') },
    { v: 2, label: t('fria.medium') },
    { v: 3, label: t('fria.high') },
  ]
  const severities = [
    { v: 1, label: t('fria.minor') },
    { v: 2, label: t('fria.significant') },
    { v: 3, label: t('fria.severe') },
  ]

  const risk = score !== null ? combinedRisk(score) : null

  return (
    <div className="space-y-3">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        {/* Todennäköisyys */}
        <div>
          <p className="mb-1.5 text-xs font-medium text-muted-foreground">{t('fria.likelihood')}</p>
          <div className="flex gap-1.5">
            {likelihoods.map(({ v, label }) => (
              <button
                key={v}
                type="button"
                onClick={() =>
                  onChange(questionId, { likelihood: v, severity: severity || 1 })
                }
                className={`flex-1 rounded border py-1.5 text-xs font-medium transition-all ${
                  likelihood === v
                    ? v === 1
                      ? 'border-green-400 bg-green-100 text-green-800'
                      : v === 2
                      ? 'border-yellow-400 bg-yellow-100 text-yellow-800'
                      : 'border-red-400 bg-red-100 text-red-800'
                    : 'border-gray-200 bg-white hover:bg-gray-50'
                }`}
              >
                {v} — {label}
              </button>
            ))}
          </div>
        </div>

        {/* Vakavuus */}
        <div>
          <p className="mb-1.5 text-xs font-medium text-muted-foreground">{t('fria.severity')}</p>
          <div className="flex gap-1.5">
            {severities.map(({ v, label }) => (
              <button
                key={v}
                type="button"
                onClick={() =>
                  onChange(questionId, { likelihood: likelihood || 1, severity: v })
                }
                className={`flex-1 rounded border py-1.5 text-xs font-medium transition-all ${
                  severity === v
                    ? v === 1
                      ? 'border-green-400 bg-green-100 text-green-800'
                      : v === 2
                      ? 'border-yellow-400 bg-yellow-100 text-yellow-800'
                      : 'border-red-400 bg-red-100 text-red-800'
                    : 'border-gray-200 bg-white hover:bg-gray-50'
                }`}
              >
                {v} — {label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Kombinoitu tulos */}
      {score !== null && risk && (
        <div className={`flex items-center gap-2 rounded border px-3 py-1.5 text-xs font-medium ${risk.color}`}>
          <span>{t('fria.combined_risk')}: {likelihood} × {severity} = {score}/9</span>
          <span className="ml-1 font-semibold">{t(risk.key)}</span>
        </div>
      )}
    </div>
  )
}

// ---------------------------------------------------------------------------
// Pääkomponentti
// ---------------------------------------------------------------------------

export default function FriaWizard() {
  const navigate = useNavigate()
  const { t } = useTranslation()
  const [params] = useSearchParams()
  const systemId = params.get('systemId') || ''

  const TOTAL_STEPS = 11
  const [step, setStep] = useState(0)

  const [systemName, setSystemName] = useState('')
  const [systemDesc, setSystemDesc] = useState('')
  const [assessor, setAssessor] = useState('')
  const [purpose, setPurpose] = useState('')
  const [affectedGroups, setAffectedGroups] = useState('')

  const [dpiaExists, setDpiaExists] = useState<boolean | null>(null)
  const [dpiaRef, setDpiaRef] = useState('')
  const [dpiaDate, setDpiaDate] = useState('')
  const [dpiaCovers, setDpiaCovers] = useState<string[]>([])

  const [answers, setAnswers] = useState<Record<string, QuestionScore>>({})
  const [mitigations, setMitigations] = useState<Mitigation[]>([])
  const [submitting, setSubmitting] = useState(false)

  const catIndex = step >= 2 && step <= 8 ? step - 2 : -1
  const currentCat = catIndex >= 0 ? CATEGORIES[catIndex] : null

  const isIntro = step === 0
  const isDpia = step === 1
  const isCat = step >= 2 && step <= 8
  const isMitigations = step === 9
  const isSummary = step === 10

  function setAnswer(questionId: string, score: QuestionScore) {
    setAnswers((prev) => ({ ...prev, [questionId]: score }))
  }

  function toggleDpiaCovers(key: string) {
    setDpiaCovers((prev) =>
      prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]
    )
  }

  function collectHighRisks(): { qid: string; text: string; cat: string; score: number }[] {
    const risks: { qid: string; text: string; cat: string; score: number }[] = []
    for (const cat of CATEGORIES) {
      for (const q of cat.questions) {
        const s = answers[q.id]
        if (s) {
          const cs = combinedScore(s)
          if (cs >= 5) {
            risks.push({ qid: q.id, text: q.text, cat: cat.name, score: cs })
          }
        }
      }
    }
    return risks
  }

  function addMitigation(qid: string) {
    setMitigations((prev) => {
      if (prev.find((m) => m.risk_ref === qid)) return prev
      return [...prev, { risk_ref: qid, technical: '', organizational: '', procedural: '', monitoring: '' }]
    })
  }

  function updateMitigation(qid: string, field: keyof Mitigation, value: string) {
    setMitigations((prev) =>
      prev.map((m) => (m.risk_ref === qid ? { ...m, [field]: value } : m))
    )
  }

  async function handleSubmit() {
    setSubmitting(true)
    try {
      const result = await friaApi.create({
        system_id: systemId || undefined,
        system_name: systemName,
        system_description: `${systemDesc}\n\nKäyttötarkoitus: ${purpose}\nKohdejoukko: ${affectedGroups}`.trim(),
        assessor,
        assessment_type: 'manual',
        answers,
        dpia_reference: dpiaRef,
        dpia_date: dpiaDate,
        dpia_covers: dpiaCovers,
        mitigations,
        status: 'completed',
      } as any)
      navigate(`/fria/${result.id}`)
    } catch (err) {
      alert('Virhe: ' + (err as Error).message)
    } finally {
      setSubmitting(false)
    }
  }

  const progress = (step / (TOTAL_STEPS - 1)) * 100
  const canGoNext = step === 0 ? systemName.trim().length > 0 : true

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold">{t('fria.title')}</h1>
        <p className="text-sm text-muted-foreground">{t('fria.subtitle')}</p>
      </div>

      {/* Progress */}
      <div className="flex items-center gap-3">
        <div className="h-2 flex-1 rounded-full bg-gray-100">
          <div
            className="h-2 rounded-full bg-primary transition-all"
            style={{ width: `${progress}%` }}
          />
        </div>
        <span className="shrink-0 text-xs text-muted-foreground">
          {step + 1}/{TOTAL_STEPS}
        </span>
      </div>

      {/* Step 0 — Perustiedot */}
      {isIntro && (
        <div className="space-y-4 rounded-lg border p-6">
          <h2 className="text-lg font-semibold">{t('fria.system_info')}</h2>
          <div>
            <label className="mb-1 block text-sm font-medium">{t('fria.system_name')} *</label>
            <input
              value={systemName}
              onChange={(e) => setSystemName(e.target.value)}
              placeholder="esim. Varhaiskasvatuksen hakujärjestelmä"
              className="w-full rounded-md border px-3 py-2 text-sm"
              required
            />
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium">{t('fria.description')} *</label>
            <textarea
              value={systemDesc}
              onChange={(e) => setSystemDesc(e.target.value)}
              rows={3}
              placeholder="Mitä järjestelmä tekee?"
              className="w-full rounded-md border px-3 py-2 text-sm"
              required
            />
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium">{t('fria.purpose')}</label>
            <input
              value={purpose}
              onChange={(e) => setPurpose(e.target.value)}
              placeholder="esim. Palvelupaikkojen automaattinen kohdentaminen"
              className="w-full rounded-md border px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium">{t('fria.affected_groups')}</label>
            <input
              value={affectedGroups}
              onChange={(e) => setAffectedGroups(e.target.value)}
              placeholder="esim. Tamperelaiset lapsiperheet"
              className="w-full rounded-md border px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium">{t('fria.assessor')}</label>
            <input
              value={assessor}
              onChange={(e) => setAssessor(e.target.value)}
              placeholder="Nimi tai titteli"
              className="w-full rounded-md border px-3 py-2 text-sm"
            />
          </div>
        </div>
      )}

      {/* Step 1 — DPIA-integraatio */}
      {isDpia && (
        <div className="space-y-4 rounded-lg border p-6">
          <div>
            <h2 className="text-lg font-semibold">{t('fria.dpia_integration')}</h2>
            <p className="text-sm text-muted-foreground">{t('fria.dpia_integration_desc')}</p>
          </div>
          <div className="space-y-3">
            <button
              type="button"
              onClick={() => setDpiaExists(true)}
              className={`flex w-full items-center gap-3 rounded-lg border px-4 py-3 text-left text-sm ${dpiaExists === true ? 'border-blue-400 bg-blue-50' : 'hover:bg-accent'}`}
            >
              <CheckCircle className={`h-5 w-5 ${dpiaExists === true ? 'text-blue-600' : 'text-gray-400'}`} />
              {t('fria.dpia_exists_yes')}
            </button>
            <button
              type="button"
              onClick={() => setDpiaExists(false)}
              className={`flex w-full items-center gap-3 rounded-lg border px-4 py-3 text-left text-sm ${dpiaExists === false ? 'border-gray-400 bg-gray-50' : 'hover:bg-accent'}`}
            >
              <AlertTriangle className={`h-5 w-5 ${dpiaExists === false ? 'text-gray-600' : 'text-gray-400'}`} />
              {t('fria.dpia_exists_no')}
            </button>
          </div>

          {dpiaExists && (
            <div className="space-y-3 rounded-md bg-blue-50 p-4">
              <div>
                <label className="mb-1 block text-sm font-medium">{t('fria.dpia_reference')}</label>
                <input
                  value={dpiaRef}
                  onChange={(e) => setDpiaRef(e.target.value)}
                  placeholder="esim. DPIA-2025-003"
                  className="w-full rounded-md border px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-1 block text-sm font-medium">{t('fria.dpia_date')}</label>
                <input
                  type="date"
                  value={dpiaDate}
                  onChange={(e) => setDpiaDate(e.target.value)}
                  className="w-full rounded-md border px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="mb-2 block text-sm font-medium">{t('fria.dpia_covers_label')}</label>
                <div className="space-y-2">
                  {CATEGORIES.filter((c) => c.dpiaCoverage !== 'none').map((cat) => (
                    <button
                      key={cat.key}
                      type="button"
                      onClick={() => toggleDpiaCovers(cat.key)}
                      className={`flex w-full items-center gap-2 rounded border px-3 py-2 text-left text-sm ${
                        dpiaCovers.includes(cat.key)
                          ? 'border-blue-400 bg-blue-100 text-blue-800'
                          : 'bg-white hover:bg-gray-50'
                      }`}
                    >
                      <span>{dpiaCovers.includes(cat.key) ? '☑' : '☐'}</span>
                      <span>{cat.name}</span>
                      <DpiaBadge coverage={cat.dpiaCoverage} t={t} />
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Steps 2-8 — 7 klusteria */}
      {isCat && currentCat && (
        <div className="space-y-4 rounded-lg border p-6">
          <div className="flex items-start justify-between gap-3">
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-lg font-semibold">
                  {catIndex + 1}. {currentCat.name}
                </h2>
                <DpiaBadge coverage={currentCat.dpiaCoverage} t={t} />
              </div>
              <p className="text-xs text-muted-foreground">
                {currentCat.charterRef} | {currentCat.aiActRef}
              </p>
            </div>
          </div>

          {currentCat.dpiaCoverage !== 'none' && dpiaCovers.includes(currentCat.key) && (
            <div className="flex items-start gap-2 rounded-md bg-blue-50 border border-blue-200 p-3 text-sm text-blue-800">
              <Info className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{t('fria.dpia_covered_note')}</span>
            </div>
          )}

          <div className="space-y-6">
            {currentCat.questions.map((q) => {
              const val = answers[q.id]
              return (
                <div key={q.id} className="space-y-3 rounded-md bg-muted/30 p-4">
                  <div>
                    <p className="text-sm font-medium">{q.text}</p>
                    <p className="mt-1 text-xs text-muted-foreground">{q.guidance}</p>
                  </div>
                  <LikelihoodSeverityPicker
                    questionId={q.id}
                    value={val}
                    onChange={setAnswer}
                    t={t}
                  />
                </div>
              )
            })}
          </div>

          {(() => {
            const { avg, filled, total } = categoryAvg(currentCat.key, answers)
            if (filled === 0) return null
            const risk = combinedRisk(avg)
            return (
              <div className={`flex items-center justify-between rounded-md border px-4 py-3 ${risk.color}`}>
                <span className="text-sm font-medium">
                  {t('fria.category_result')}: {avg.toFixed(1)}/9.0
                </span>
                <span className="font-semibold text-sm">{t(risk.key)}</span>
                <span className="text-xs">{filled}/{total} {t('fria.answered')}</span>
              </div>
            )
          })()}
        </div>
      )}

      {/* Step 9 — Lieventämistoimenpiteet */}
      {isMitigations && (
        <div className="space-y-4 rounded-lg border p-6">
          <div>
            <h2 className="text-lg font-semibold">{t('fria.mitigations_title')}</h2>
            <p className="text-sm text-muted-foreground">{t('fria.mitigations_desc')}</p>
          </div>

          {(() => {
            const highRisks = collectHighRisks()
            if (highRisks.length === 0) {
              return (
                <div className="rounded-md bg-green-50 border border-green-200 p-4 text-sm text-green-800">
                  {t('fria.no_high_risks')}
                </div>
              )
            }
            return (
              <div className="space-y-6">
                {highRisks.map((r) => {
                  const risk = combinedRisk(r.score)
                  const mit = mitigations.find((m) => m.risk_ref === r.qid) ?? {
                    risk_ref: r.qid, technical: '', organizational: '', procedural: '', monitoring: '',
                  }
                  const isAdded = mitigations.some((m) => m.risk_ref === r.qid)

                  return (
                    <div key={r.qid} className="space-y-3 rounded-lg border p-4">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <p className="text-sm font-medium">{r.text}</p>
                          <p className="text-xs text-muted-foreground">{r.cat}</p>
                        </div>
                        <span className={`shrink-0 rounded border px-2 py-0.5 text-xs font-medium ${risk.color}`}>
                          {r.score}/9 — {t(risk.key)}
                        </span>
                      </div>

                      {!isAdded ? (
                        <button
                          type="button"
                          onClick={() => addMitigation(r.qid)}
                          className="text-sm text-primary hover:underline"
                        >
                          {t('fria.add_mitigation')}
                        </button>
                      ) : (
                        <div className="space-y-2">
                          {(
                            [
                              { field: 'technical' as const, label: t('fria.technical') },
                              { field: 'organizational' as const, label: t('fria.organizational') },
                              { field: 'procedural' as const, label: t('fria.procedural') },
                              { field: 'monitoring' as const, label: t('fria.monitoring') },
                            ]
                          ).map(({ field, label }) => (
                            <div key={field}>
                              <label className="mb-0.5 block text-xs font-medium text-muted-foreground">
                                {label}
                              </label>
                              <input
                                value={mit[field]}
                                onChange={(e) => updateMitigation(r.qid, field, e.target.value)}
                                placeholder={`${label}...`}
                                className="w-full rounded border px-3 py-1.5 text-sm"
                              />
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>
            )
          })()}
        </div>
      )}

      {/* Step 10 — Yhteenveto */}
      {isSummary && (
        <div className="space-y-4 rounded-lg border p-6">
          <h2 className="text-lg font-semibold">{t('fria.summary')}</h2>
          <p className="text-sm text-muted-foreground">
            <strong>{systemName}</strong> — {systemDesc.substring(0, 120)}{systemDesc.length > 120 ? '...' : ''}
          </p>

          <div className="space-y-2">
            {CATEGORIES.map((cat) => {
              const { avg, filled, total } = categoryAvg(cat.key, answers)
              const risk = combinedRisk(avg)
              const pct = (avg / 9) * 100
              return (
                <div key={cat.key} className="flex items-center gap-3">
                  <span className="w-52 shrink-0 text-xs">{cat.name}</span>
                  <div className="h-3 flex-1 rounded-full bg-gray-100">
                    <div
                      className={`h-3 rounded-full transition-all ${
                        avg <= 2 ? 'bg-green-500' : avg <= 4 ? 'bg-yellow-500' : avg <= 6 ? 'bg-orange-500' : 'bg-red-500'
                      }`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                  <span className={`w-32 rounded border px-2 py-0.5 text-center text-xs font-medium ${risk.color}`}>
                    {avg > 0 ? avg.toFixed(1) : '—'}/9
                  </span>
                  <span className="w-20 text-right text-xs text-muted-foreground">
                    {filled}/{total}
                  </span>
                </div>
              )
            })}
          </div>

          {(() => {
            const avg = overallAvg(answers)
            const risk = combinedRisk(avg)
            return (
              <div className={`mt-4 rounded-lg border p-4 ${risk.color}`}>
                <div className="text-center">
                  <div className="text-3xl font-bold">{avg.toFixed(1)}/9.0</div>
                  <div className="text-lg font-semibold">{t(risk.key)}</div>
                  <div className="text-sm">Todennäköisyys × vakavuus -asteikolla</div>
                </div>
              </div>
            )
          })()}

          {dpiaRef && (
            <div className="rounded-md bg-blue-50 border border-blue-200 p-3 text-sm">
              <span className="font-medium text-blue-800">{t('fria.dpia_reference_label')}: </span>
              <span className="text-blue-700">{dpiaRef}</span>
              {dpiaCovers.length > 0 && (
                <span className="ml-2 text-blue-600">
                  {t('fria.categories_covered', { count: dpiaCovers.length })}
                </span>
              )}
            </div>
          )}

          {mitigations.length > 0 && (
            <div className="rounded-md bg-gray-50 p-3 text-sm">
              <span className="font-medium">
                {t('fria.mitigations_documented', { count: mitigations.length })}
              </span>
            </div>
          )}
        </div>
      )}

      {/* Navigointi */}
      <div className="flex justify-between">
        <button
          type="button"
          onClick={() => setStep((s) => Math.max(0, s - 1))}
          disabled={step === 0}
          className="inline-flex items-center gap-1 rounded-md border px-4 py-2 text-sm hover:bg-accent disabled:opacity-30"
        >
          <ChevronLeft className="h-4 w-4" /> {t('common.previous')}
        </button>

        {isSummary ? (
          <button
            type="button"
            onClick={handleSubmit}
            disabled={submitting || !systemName}
            className="inline-flex items-center gap-2 rounded-md bg-primary px-6 py-2 text-sm font-medium text-primary-foreground hover:opacity-90 disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            {submitting ? t('fria.submitting') : t('fria.submit')}
          </button>
        ) : (
          <button
            type="button"
            onClick={() => setStep((s) => Math.min(TOTAL_STEPS - 1, s + 1))}
            disabled={!canGoNext}
            className="inline-flex items-center gap-1 rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:opacity-90 disabled:opacity-50"
          >
            {t('common.next')} <ChevronRight className="h-4 w-4" />
          </button>
        )}
      </div>
    </div>
  )
}
