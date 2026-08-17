require('dotenv').config();
process.env.NODE_TLS_REJECT_UNAUTHORIZED = '0';

const express = require('express');
const axios = require('axios');
const cors = require('cors');

const { wrapper } = require('axios-cookiejar-support');
const { CookieJar } = require('tough-cookie');

const app = express();

// =========================================================
// 1. CRITICAL: CORS CONFIGURATION
// =========================================================
app.use(cors({
    methods: ['GET', 'POST', 'PATCH', 'OPTIONS'],
    credentials: true
}));

app.use(express.json({ limit: '50mb' }));
app.use(express.urlencoded({ limit: '50mb', extended: true }));

/*
   COOKIE JAR
*/
const jar = new CookieJar();

/*
   AXIOS CLIENT
*/
const client = wrapper(
    axios.create({
        jar,
        params: {
            'sap-client': '100',
            'saml2': 'disabled'
        },
        headers: {
            'X-Requested-With': 'XMLHttpRequest',
            'DataServiceVersion': '2.0',
            'Accept': 'application/json'
        }
    })
);

/*
   SAP CONFIG
*/
//const EXPO_PUBLIC_SAP_BASE_URL = 'https://emdcindpwebapp1-bag2gfhjd9d4gkh6.centralindia-01.azurewebsites.net/api/NGD/ZIT_DISP_INTL_ANALYTICS_SRV';
const EXPO_PUBLIC_SAP_BASE_URL = 'https://emdcindpwebapp1-bag2gfhjd9d4gkh6.centralindia-01.azurewebsites.net/api/NGQ/ZIT_DISP_INTL_ANALYTICS_SRV';
/*
   OAUTH CONFIG & TOKEN MANAGER
*/
const EXPO_PUBLIC_OAUTH_URL = 'https://login.microsoftonline.com/d016aebd-1f96-4dd1-a22b-eeb0201fb61e/oauth2/token?sap-client=100';
const EXPO_PUBLIC_CLIENT_ID = '6225aa6f-d228-4127-8f88-81b08e2aca69';
const EXPO_PUBLIC_CLIENT_SECRET = process.env.CLIENT_SECRET || '';
const EXPO_PUBLIC_SCOPE = 'api://6225aa6f-d228-4127-8f88-81b08e2aca69/Sap.Odata.Access';

let cachedToken = null;
let tokenExpiration = null;

async function getAccessToken() {
    if (!EXPO_PUBLIC_OAUTH_URL) return ''; // Support basic auth or no auth if not configured
    if (cachedToken && tokenExpiration && Date.now() < tokenExpiration) {
        return cachedToken;
    }

    try {
        console.log('\nFetching new OAuth Access Token from Microsoft...');
        const payload = new URLSearchParams({
            grant_type: 'client_credentials',
            client_id: EXPO_PUBLIC_CLIENT_ID,
            client_secret: EXPO_PUBLIC_CLIENT_SECRET,
            scope: EXPO_PUBLIC_SCOPE
        });

        const response = await axios.post(EXPO_PUBLIC_OAUTH_URL, payload.toString(), {
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded'
            }
        });

        cachedToken = response.data.access_token;
        const expiresInSeconds = response.data.expires_in || 3599;
        tokenExpiration = Date.now() + (expiresInSeconds - 300) * 1000;

        console.log('Microsoft Token Fetched Successfully.');
        return cachedToken;
    } catch (error) {
        console.error('Failed to fetch OAuth Token:', error.response?.data || error.message);
        throw new Error('OAuth authentication failed');
    }
}

// ── Normalize Invoice Function (from Python) ──
function normalizeInvoice(raw) {
    const parseFloatSafe = (val) => {
        if (!val) return 0;
        const p = parseFloat(val);
        return isNaN(p) ? 0 : p;
    };

    const parseIntSafe = (val) => {
        if (val === null || val === undefined || val === '') return 0;
        const p = parseInt(val, 10);
        return isNaN(p) ? 0 : p;
    };

    // Parse SAP date /Date(1705622400000)/
    const parseDate = (val) => {
        if (!val) return null;
        const match = val.match(/\/Date\((\d+)\)\//);
        if (match) return new Date(parseInt(match[1], 10)).toISOString().split('T')[0];
        return val;
    };

    return {
        invoice_no: raw.Vbeln || '',
        invoice_date: parseDate(raw.Fkdat),
        depot: raw.Werks || '',
        depot_name: raw.DepotName || '',
        zone: raw.Regio || '',
        channel: raw.Vtweg || '',
        division: raw.Spart || '',
        customer_id: raw.Kunnr || '',
        customer_name: raw.Name1 || '',
        town: raw.Ort01 || '',
        route_code: raw.Route || '',
        order_receiving_date: parseDate(raw.OrdErdat),
        order_creation_time: raw.OrdErzet,
        payment_receiving_date: parseDate(raw.PayErdat),
        billing_creation_time: raw.PayErzet,
        no_of_cases: parseFloatSafe(raw.Fkimg),
        invoice_value: parseFloatSafe(raw.Netwr),
        gross_weight_kg: parseFloatSafe(raw.GrossWt),
        distance_km: parseFloatSafe(raw.Distz),
        edd: parseDate(raw.Edd),
        transporter: (raw.Transporter || raw.Tdname || raw.CarrName || raw.Lifex || raw.ForwardAgent || '').trim(),
        lr_no: raw.LrNo || '',
        vehicle_type: raw.VehicleType || '',
        vehicle_no: raw.VehicleNo || '',
        dispatch_date: parseDate(raw.DispatchDate || raw.Disptdat || raw.Dispdat || raw.Wadat_ist),
        actual_delivery_date: parseDate(raw.ActDelDate),
        cancel_date: parseDate(raw.CanDate),
        cancel_reason: raw.CanRsn || raw.CancelReason || '',
        credit_note: raw.CreditNote || '',
        receiving_date: parseDate(raw.RecDate),
        return_type: raw.ReturnType || '',
        return_value: parseFloatSafe(raw.RetVal || raw.ReturnValue),
        pod_url: raw.PodUrl || '',
        agreed_tat: parseIntSafe(raw.Tat || raw.AgreedTat),
        delay_dispatch: parseIntSafe(raw.DelayDispatch),
        delay_delivery: parseIntSafe(raw.DelayDelivery),
        total_delay: parseIntSafe(raw.TotalDelay),
        status: raw.Status || 'Pending',
        source: raw.Source || 'sap_live',
        _raw: raw
    };
}


const apiRouter = express.Router();
app.use('/', apiRouter);

// ── Auth ─────────────────────────────────────────────────────────────────

apiRouter.post("/auth/otp", async (req, res) => {
    try {
        const { email } = req.body;
        const accessToken = await getAccessToken();
        const url = `${EXPO_PUBLIC_SAP_BASE_URL}/OtpGenSet(Email='${email}')?$format=json`;

        const response = await client.get(url, {
            headers: accessToken ? { 'Authorization': `Bearer ${accessToken}` } : {}
        });

        const data = response.data?.d || response.data;
        if (data && data.Type && data.Type.toUpperCase() === 'E') {
            return res.status(400).json({ error: data.Message || 'Failed to send OTP' });
        }
        res.json({ sent: true });
    } catch (error) {
        res.status(500).json({ error: error.response?.data?.error?.message?.value || error.message });
    }
});

apiRouter.post("/auth/login", async (req, res) => {
    try {
        const { email, otp } = req.body;
        const accessToken = await getAccessToken();

        const tokenResponse = await client.get(
            `${EXPO_PUBLIC_SAP_BASE_URL}/OtpGenSet?$format=json`,
            { headers: { 'X-CSRF-Token': 'Fetch', 'Authorization': `Bearer ${accessToken}` } }
        );
        const csrfToken = tokenResponse.headers['x-csrf-token'];
        const cookies = tokenResponse.headers['set-cookie'];

        const payload = {
            Email: email,
            Otp: otp,
            Type: "",
            Message: "",
            Role: "",
            Name: "",
            PendNo: "",
            RetNo: "",
            CompNo: "",
            CancNo: "",
            DispNo: "",
            NAV_LoginToDepot: { results: [{ Werks: "" }] },
            NAV_LoginToInv: {
                results: [{
                    Vbeln: "", Fkdat: null, Werks: "", Regio: "", Vtweg: "", Spart: "", Kunnr: "", Name1: "",
                    Bzirk: "", OrdErdat: null, OrdErzet: null, PayErdat: null, PayErzet: null,
                    Fkimg: null, Netwr: null, GrossWt: null
                }]
            }
        };

        const response = await client.post(`${EXPO_PUBLIC_SAP_BASE_URL}/LoginSet`, payload, {
            headers: {
                'X-CSRF-Token': csrfToken,
                'Cookie': cookies,
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${accessToken}`
            }
        });

        const raw = response.data?.d || response.data;
        if (raw.Type && raw.Type.toUpperCase() === 'E') {
            return res.status(401).json({ error: raw.Message || 'SAP login failed' });
        }

        const invList = (raw.NAV_LoginToInv?.results || []).map(normalizeInvoice);
        let werksList = (raw.NAV_LoginToDepot?.results || []).map(r => r.Werks).filter(Boolean);
        if (!werksList.length) {
            werksList = [...new Set(invList.map(inv => inv.depot).filter(Boolean))].sort();
        }

        const roleMap = { "D": "depot", "H": "hq" };

        const parseIntSafe = (val) => {
            if (val === null || val === undefined || String(val).trim() === '') return null;
            const num = parseInt(val, 10);
            return isNaN(num) ? null : num;
        };

        const jwt = require('jsonwebtoken');
        const JWT_SECRET = process.env.JWT_SECRET || 'secret';
        const role = roleMap[raw.Role] || "depot";
        const depot_number = werksList.length ? werksList[0] : "";
        const token = jwt.sign({ email, role, depot_number, depots: werksList }, JWT_SECRET);

        res.json({
            token,
            email: raw.Email || email,
            role,
            name: raw.Name || '',
            depots: werksList,
            depot_number,
            depot_name: werksList[0] || "",
            sap_kpi: {
                pend_no: parseIntSafe(raw.PendNo),
                disp_no: parseIntSafe(raw.DispNo),
                comp_no: parseIntSafe(raw.CompNo),
                canc_no: parseIntSafe(raw.CancNo),
                ret_no: parseIntSafe(raw.RetNo),
            },
            invoices: invList,
        });

    } catch (error) {
        res.status(500).json({ error: error.response?.data?.error?.message?.value || error.message });
    }
});


// ── Invoice endpoints (using GET for fetching lists) ──
async function fetchInvoicesRaw(entitySet, email) {
    const accessToken = await getAccessToken();
    const url = `${EXPO_PUBLIC_SAP_BASE_URL}/${entitySet}?$filter=Email eq '${email}'&$format=json`;
    const response = await client.get(url, {
        headers: accessToken ? { 'Authorization': `Bearer ${accessToken}` } : {}
    });
    const results = response.data?.d?.results || [];
    return results.map(normalizeInvoice);
}

async function fetchInvoices(entitySet, email, res) {
    try {
        const normalized = await fetchInvoicesRaw(entitySet, email);
        res.json(normalized);
    } catch (error) {
        res.status(500).json({ error: error.response?.data?.error?.message?.value || error.message });
    }
}

apiRouter.get("/invoices/pending", (req, res) => fetchInvoices("InvoicePendSet", req.query.email || '', res));
apiRouter.get("/invoices/dispatched", (req, res) => fetchInvoices("InvoiceDispSet", req.query.email || '', res));
apiRouter.get("/invoices/completed", (req, res) => fetchInvoices("InvoiceCompSet", req.query.email || '', res));
apiRouter.get("/invoices/returned", (req, res) => fetchInvoices("InvoiceRetSet", req.query.email || '', res));
apiRouter.get("/invoices/cancelled", (req, res) => fetchInvoices("InvoiceCanSet", req.query.email || '', res));

apiRouter.get("/invoices/refresh", async (req, res) => {
    try {
        const email = req.query.email || '';
        if (!email) return res.status(400).json({ error: "Email is required" });

        const [pend, disp, comp, ret, canc] = await Promise.all([
            fetchInvoicesRaw("InvoicePendSet", email).catch(() => []),
            fetchInvoicesRaw("InvoiceDispSet", email).catch(() => []),
            fetchInvoicesRaw("InvoiceCompSet", email).catch(() => []),
            fetchInvoicesRaw("InvoiceRetSet", email).catch(() => []),
            fetchInvoicesRaw("InvoiceCanSet", email).catch(() => [])
        ]);

        res.json([...pend, ...disp, ...comp, ...ret, ...canc]);
    } catch (error) {
        res.status(500).json({ error: error.response?.data?.error?.message?.value || error.message });
    }
});

// Actions

apiRouter.post("/actions/dispatch", async (req, res) => {
    try {
        const { invoice_no, werks, dispatch_date, lr_no, vehicle_no, vehicle_type, transporter, cases } = req.body;
        const accessToken = await getAccessToken();
        const tokenResponse = await client.get(`${SAP_BASE_URL}/OtpGenSet?$format=json`, {
            headers: { 'X-CSRF-Token': 'Fetch', 'Authorization': `Bearer ${accessToken}` }
        });
        const csrfToken = tokenResponse.headers['x-csrf-token'];
        const cookies = tokenResponse.headers['set-cookie'];

        const formatSAPDate = (dateStr) => {
            if (!dateStr) return null;
            return `\/Date(${new Date(dateStr).getTime()})\/`;
        };

        const payload = {
            Vbeln: invoice_no,
            Werks: werks,
            DispatchDate: formatSAPDate(dispatch_date),
            LrNo: lr_no,
            VehicleNo: vehicle_no,
            VehicleType: vehicle_type,
            Transporter: transporter,
            Fkimg: cases ? cases.toString() : ""
        };

        await client.post(`${EXPO_PUBLIC_SAP_BASE_URL}/InvoiceDispSet`, payload, {
            headers: {
                'X-CSRF-Token': csrfToken,
                'Cookie': cookies,
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${accessToken}`
            }
        });
        res.json({ ok: true });
    } catch (error) {
        res.status(500).json({ error: error.response?.data?.error?.message?.value || error.message });
    }
});

apiRouter.post("/actions/complete", async (req, res) => {
    try {
        const { invoice_no, werks, actual_delivery_date } = req.body;
        const accessToken = await getAccessToken();
        const tokenResponse = await client.get(`${SAP_BASE_URL}/OtpGenSet?$format=json`, {
            headers: { 'X-CSRF-Token': 'Fetch', 'Authorization': `Bearer ${accessToken}` }
        });
        const csrfToken = tokenResponse.headers['x-csrf-token'];
        const cookies = tokenResponse.headers['set-cookie'];

        const formatSAPDate = (dateStr) => {
            if (!dateStr) return null;
            return `\/Date(${new Date(dateStr).getTime()})\/`;
        };

        const payload = {
            Vbeln: invoice_no,
            Werks: werks,
            ActDelDate: formatSAPDate(actual_delivery_date)
        };

        await client.post(`${EXPO_PUBLIC_SAP_BASE_URL}/InvoiceCompSet`, payload, {
            headers: {
                'X-CSRF-Token': csrfToken,
                'Cookie': cookies,
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${accessToken}`
            }
        });
        res.json({ ok: true });
    } catch (error) {
        res.status(500).json({ error: error.response?.data?.error?.message?.value || error.message });
    }
});

apiRouter.post("/actions/return", async (req, res) => {
    try {
        const { invoice_no, werks, receiving_date, cancel_reason } = req.body;
        const accessToken = await getAccessToken();
        const tokenResponse = await client.get(`${EXPO_PUBLIC_SAP_BASE_URL}/OtpGenSet?$format=json`, {
            headers: { 'X-CSRF-Token': 'Fetch', 'Authorization': `Bearer ${accessToken}` }
        });
        const csrfToken = tokenResponse.headers['x-csrf-token'];
        const cookies = tokenResponse.headers['set-cookie'];

        const formatSAPDate = (dateStr) => {
            if (!dateStr) return null;
            return `\/Date(${new Date(dateStr).getTime()})\/`;
        };

        const payload = {
            Vbeln: invoice_no,
            Werks: werks,
            RecDate: formatSAPDate(receiving_date),
            CanRsn: cancel_reason
        };

        await client.post(`${EXPO_PUBLIC_SAP_BASE_URL}/InvoiceRetSet`, payload, {
            headers: {
                'X-CSRF-Token': csrfToken,
                'Cookie': cookies,
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${accessToken}`
            }
        });
        res.json({ ok: true });
    } catch (error) {
        res.status(500).json({ error: error.response?.data?.error?.message?.value || error.message });
    }
});

apiRouter.post("/actions/cancel", async (req, res) => {
    try {
        const { invoice_no, werks, cancel_date, cancel_reason } = req.body;
        const accessToken = await getAccessToken();
        const tokenResponse = await client.get(`${EXPO_PUBLIC_SAP_BASE_URL}/OtpGenSet?$format=json`, {
            headers: { 'X-CSRF-Token': 'Fetch', 'Authorization': `Bearer ${accessToken}` }
        });
        const csrfToken = tokenResponse.headers['x-csrf-token'];
        const cookies = tokenResponse.headers['set-cookie'];

        const formatSAPDate = (dateStr) => {
            if (!dateStr) return null;
            return `\/Date(${new Date(dateStr).getTime()})\/`;
        };

        const payload = {
            Vbeln: invoice_no,
            Werks: werks,
            CanDate: formatSAPDate(cancel_date),
            CanRsn: cancel_reason
        };

        await client.post(`${EXPO_PUBLIC_SAP_BASE_URL}/InvoiceCanSet`, payload, {
            headers: {
                'X-CSRF-Token': csrfToken,
                'Cookie': cookies,
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${accessToken}`
            }
        });
        res.json({ ok: true });
    } catch (error) {
        res.status(500).json({ error: error.response?.data?.error?.message?.value || error.message });
    }
});

apiRouter.get("/transport", async (req, res) => {
    try {
        const { route_code } = req.query;
        if (!route_code) return res.json([]);
        const accessToken = await getAccessToken();
        const url = `${EXPO_PUBLIC_SAP_BASE_URL}/TransportSet?$filter=Route eq '${route_code}'&$format=json`;
        const response = await client.get(url, {
            headers: accessToken ? { 'Authorization': `Bearer ${accessToken}` } : {}
        });
        const results = response.data?.d?.results || [];
        const names = [...new Set(results.map(r => (r.Transporter || "").trim()).filter(Boolean))].sort();
        res.json(names);
    } catch (error) {
        res.status(500).json({ error: error.response?.data?.error?.message?.value || error.message });
    }
});

apiRouter.get("/health", (req, res) => {
    res.json({ status: "ok" });
});

/*
   START SERVER
*/
app.listen(3001, '0.0.0.0', () => {
    console.lo
});
