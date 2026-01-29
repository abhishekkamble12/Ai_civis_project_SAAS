// Types are used in the interface but not imported as values to avoid lints
// import type { Message, DynamicComponent, AgentActivity } from '../stores/useChatStore';

export interface DemoStep {
    type: 'message' | 'activity' | 'wait' | 'voice' | 'clear';
    delay?: number;
    data?: any;
}

export const DEMO_SCRIPT: DemoStep[] = [
    // 1. Initial User Query
    { type: 'wait', delay: 1000 },
    {
        type: 'voice',
        data: { text: "I need help understanding the maternity benefit schemes available for my sister in Maharashtra." }
    },
    {
        type: 'message',
        data: {
            role: 'user',
            content: "I need help understanding the maternity benefit schemes available for my sister in Maharashtra.",
            timestamp: Date.now(),
        }
    },

    // 2. Supervisor Thinking
    { type: 'activity', data: { agentId: 'supervisor', status: 'thinking', thought: 'Analyzing intent: Government Scheme (Healthcare)' } },
    { type: 'wait', delay: 1500 },

    // 3. Supervisor Routing
    { type: 'activity', data: { agentId: 'supervisor', status: 'active', thought: 'Routing to Healthcare & Legal Agents' } },
    { type: 'wait', delay: 800 },
    { type: 'activity', data: { agentId: 'healthcare', status: 'active', thought: 'Searching for Maharastra generic schemes' } },
    { type: 'activity', data: { agentId: 'legal', status: 'thinking', thought: 'Checking maternity benefit act rights' } },
    { type: 'wait', delay: 2000 },

    // 4. Healthcare Agent Response
    { type: 'activity', data: { agentId: 'healthcare', status: 'responding', thought: 'Found Pradhan Mantri Matru Vandana Yojana' } },
    {
        type: 'message',
        data: {
            role: 'assistant',
            agent: 'Healthcare',
            content: "Based on your request, I've identified two key schemes for maternity benefits in Maharashtra:\n\n1. **Pradhan Mantri Matru Vandana Yojana (PMMVY)**: A conditional cash transfer scheme for pregnant women and lactating mothers.\n2. **Janani Suraksha Yojana (JSY)**: Promotes institutional delivery among poor pregnant women.",
            timestamp: Date.now(),
        }
    },
    { type: 'wait', delay: 2000 },

    // 5. Legal Agent Response with Flowchart
    { type: 'activity', data: { agentId: 'legal', status: 'responding', thought: 'Outlining eligibility and claiming process' } },
    {
        type: 'message',
        data: {
            role: 'assistant',
            agent: 'Legal',
            content: "Legally, your sister is protected under the **Maternity Benefit Act, 1961**. Here is the reliable process to claim these benefits:",
            timestamp: Date.now(),
            dynamicComponents: [
                {
                    type: 'flowchart',
                    data: {
                        title: 'Maternity Benefit Claim Process',
                        steps: [
                            { id: '1', title: 'Registration', description: 'Register pregnancy at the nearest Anganwadi Centre (AWC) within 150 days.', status: 'completed' },
                            { id: '2', title: 'First Installment', description: 'Receive ₹1,000 after early registration.', status: 'current' },
                            { id: '3', title: 'Check-ups', description: 'Complete at least one antenatal check-up.', status: 'pending' },
                            { id: '4', title: 'Institutional Delivery', description: 'Register the birth and receive remaining benefits.', status: 'pending' }
                        ]
                    }
                }
            ]
        }
    },
    { type: 'wait', delay: 1000 },

    // 6. Procedure Agent Form
    { type: 'activity', data: { agentId: 'procedure', status: 'active', thought: 'Preparing application form assistance' } },
    {
        type: 'message',
        data: {
            role: 'assistant',
            agent: 'Procedure',
            content: "I can help you prepare the application right now. Please verify the following details to generate the Form 1-A.",
            timestamp: Date.now(),
            dynamicComponents: [
                {
                    type: 'form',
                    data: {
                        title: 'PMMVY Application Helper',
                        fields: [
                            { id: 'name', label: 'Beneficiary Name', type: 'text', placeholder: 'e.g. Anjali Sharma' },
                            { id: 'lmp', label: 'Last Menstrual Period (LMP)', type: 'date' },
                            { id: 'aadhar', label: 'Aadhar Number', type: 'text', placeholder: 'XXXX XXXX XXXX' }
                        ],
                        submitLabel: 'Generate Form'
                    }
                }
            ]
        }
    },
    { type: 'activity', data: { agentId: 'supervisor', status: 'idle', thought: 'Cycle complete' } },
    { type: 'activity', data: { agentId: 'healthcare', status: 'idle', thought: 'Cycle complete' } },
    { type: 'activity', data: { agentId: 'legal', status: 'idle', thought: 'Cycle complete' } },
    { type: 'activity', data: { agentId: 'procedure', status: 'idle', thought: 'Cycle complete' } },
];
