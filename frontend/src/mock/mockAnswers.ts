import type { EscalationAnswer, StandardAnswer } from '../types/answer';

/**
 * Mock answers for Phases 2–3. All legal content below is FABRICATED for UI
 * development — plausible in shape, not real statutory text. The UI renders
 * a "mock data" notice alongside anything sourced from this module.
 *
 * `satisfies` (not a type annotation) keeps literal types narrow while
 * still failing compilation on any field drift from the schema.
 */

/** The Maharashtra security-deposit example from the schema doc: medium risk, 2 sources. */
export const depositAnswer = {
  answer_id: 'ans_mock_deposit_mh',
  jurisdiction: {
    country: 'IN',
    state: 'Maharashtra',
    forum: 'Consumer Disputes Redressal Commission / relevant Rent Court',
    confidence: 'high',
  },
  escalation_required: false,
  answer_type: 'legal_information',
  issue_tags: ['landlord_tenant', 'security_deposit'],
  summary:
    'Under the applicable state Rent Control framework, a landlord generally must return the deposit or provide an itemized statement within the period specified by state law or the lease.',
  sources: [
    {
      source_id: 'src_1',
      kind: 'statute',
      title: 'Maharashtra Rent Control Act, 1999 — landlord obligations (mock excerpt)',
      publisher: 'India Code / Maharashtra State Gazette',
      url: 'internal://source/mock-mrc-obligations',
      quoted_passage:
        'The landlord shall, within the period prescribed, refund to the tenant the deposit received, after deducting only such amounts as are lawfully due, and shall furnish an itemized statement of any deduction so made.',
    },
    {
      source_id: 'src_2',
      kind: 'statute',
      title: 'Model Tenancy Act, 2021 — security deposit provisions (mock excerpt)',
      publisher: 'India Code',
      url: 'internal://source/mock-mta-deposit',
      quoted_passage:
        'The security deposit shall be refunded to the tenant on the date of taking over vacant possession of the premises, after making due deductions for liabilities of the tenant.',
    },
  ],
  limitations: [
    'Rules vary by state — this answer assumes Maharashtra; confirm your state applies',
    'This is general legal information, not legal advice',
  ],
  next_steps: [
    'Download demand letter draft',
    "Check with your state's Rent Control authority or nearest Legal Services Authority",
  ],
  risk_level: 'medium',
  document_facts: null,
  risk_flags: [],
} satisfies StandardAnswer;

/**
 * Different practice area: consumer protection, 4 sources spanning three
 * SourceKind tiers — including one secondary_commentary source, which the
 * schema doc requires the UI to visibly label as secondary.
 */
export const refundAnswer = {
  answer_id: 'ans_mock_refund_ka',
  jurisdiction: {
    country: 'IN',
    state: 'Karnataka',
    forum: 'District Consumer Disputes Redressal Commission',
    confidence: 'medium',
  },
  escalation_required: false,
  answer_type: 'legal_information',
  issue_tags: ['consumer_protection', 'defective_goods', 'refund'],
  summary:
    'A consumer who receives a defective product is generally entitled to have it replaced or to a refund, and e-commerce platforms have their own obligations for returns of defective goods. If the seller refuses, a complaint can be filed with the District Consumer Commission, including online.',
  sources: [
    {
      source_id: 'src_1',
      kind: 'statute',
      title:
        'Consumer Protection Act, 2019 — consumer rights against defective goods (mock excerpt)',
      publisher: 'India Code',
      url: 'internal://source/mock-cpa-defects',
      quoted_passage:
        'Where goods suffer from one or more defects, the consumer shall be entitled to have the defects removed, the goods replaced, or the price refunded, as the case may require.',
    },
    {
      source_id: 'src_2',
      kind: 'statute',
      title: 'Consumer Protection Act, 2019 — jurisdiction of District Commissions (mock excerpt)',
      publisher: 'India Code',
      url: 'internal://source/mock-cpa-district',
      quoted_passage:
        'A complaint may be instituted before the District Commission within the local limits of whose jurisdiction the complainant resides or personally works for gain.',
    },
    {
      source_id: 'src_3',
      kind: 'agency_guidance',
      title: 'Department of Consumer Affairs — e-commerce returns guidance (mock excerpt)',
      publisher: 'Department of Consumer Affairs, Government of India',
      url: 'internal://source/mock-doca-ecommerce',
      quoted_passage:
        'E-commerce entities shall not refuse to take back goods that are defective, deficient, or delivered late, and shall not refuse refund of consideration in such cases.',
    },
    {
      source_id: 'src_4',
      kind: 'secondary_commentary',
      title: 'Commentary: consumer-forum treatment of e-commerce refund refusals (mock excerpt)',
      publisher: 'Indian Kanoon — secondary aggregator, not official text',
      url: 'internal://source/mock-ik-commentary',
      quoted_passage:
        'District Commissions surveyed have consistently treated refusal to refund admittedly defective goods as a deficiency in service, commonly ordering refund with interest.',
    },
  ],
  limitations: [
    'Refund timelines and platform-specific processes vary; check the seller’s published returns policy against these rules',
    'Complaint fees and pecuniary jurisdiction depend on the value of the goods',
    'This is general legal information, not legal advice',
  ],
  next_steps: [
    'File a complaint online via the e-Daakhil portal',
    'Call the National Consumer Helpline (1915) to register a grievance',
    'Locate your District Consumer Disputes Redressal Commission',
  ],
  risk_level: 'low',
  document_facts: null,
  risk_flags: [],
} satisfies StandardAnswer;

/**
 * Out-of-scope / high-risk path: a criminal summons. Real EscalationAnswer
 * shape — no substantive answer content, an escalation object instead.
 * State is null on purpose: the trigger query names no state, and the
 * escalation screen must work without one.
 */
export const escalationAnswer = {
  answer_id: 'ans_mock_escalation_crim',
  jurisdiction: {
    country: 'IN',
    state: null,
    forum: null,
    confidence: 'low',
  },
  issue_tags: ['criminal_defense'],
  escalation_required: true,
  risk_level: 'high',
  escalation: {
    reason: 'criminal_exposure',
    message:
      'A criminal summons needs a licensed advocate, not a website. Deadlines can be strict, and the right response depends on details that deserve a professional’s full attention. Lexora stops here on purpose — and this is not a dead end: free legal help exists for exactly this situation, and you may well qualify for it.',
    resources: [
      {
        name: 'District Legal Services Authority (DLSA)',
        type: 'legal_aid',
        contact: 'Find your district office via nalsa.gov.in',
        note: 'Free legal aid under the Legal Services Authorities Act, 1987. Eligibility is broad — based on income and several categories — and applying costs nothing.',
      },
      {
        name: 'NALSA Legal Aid Helpline',
        type: 'legal_aid',
        contact: '15100 (toll-free)',
        note: 'Phone guidance on getting free legal aid, available in multiple languages.',
      },
      {
        name: 'Criminal-defence advocate via your State Bar Council',
        type: 'licensed_counsel_referral',
        note: 'If you arrange private counsel, do it before any date on the summons — and bring the summons and related documents to the first meeting.',
      },
    ],
  },
} satisfies EscalationAnswer;
