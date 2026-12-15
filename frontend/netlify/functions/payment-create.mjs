// ==============================================================================
// frontend/netlify/functions/payment-create.mjs
// Endpoint: POST /api/payment/sandbox/create (via _redirects -> /.netlify/functions/payment-create)
// ==============================================================================

const KATALOG_PAKET = {
  bulanan: { id: 'bulanan', nama: 'ReStora Pro Bulanan', harga: 49000, durasi_hari: 30 },
  tahunan: { id: 'tahunan', nama: 'ReStora Pro Tahunan', harga: 490000, durasi_hari: 365 }
}

const METODE_SANDBOX = {
  QRIS: {
    channel_midtrans: ['gopay', 'other_qris'],
    instruksi: 'Scan QR melalui aplikasi e-wallet/m-banking atau popup Midtrans Sandbox.',
    kode_bayar: 'NMID-ID2026RESTORA01'
  },
  'Kartu Kredit / Debit': {
    channel_midtrans: ['credit_card'],
    instruksi: 'Masukkan detail kartu Visa/Mastercard uji coba melalui Midtrans Sandbox.',
    kode_bayar: '4811-1111-XXXX-1114'
  },
  'VA BCA': {
    channel_midtrans: ['bca_va'],
    instruksi: 'Bayar nomor VA BCA melalui m-BCA, KlikBCA, ATM BCA, atau Midtrans Simulator.',
    kode_bayar: '70012011241023'
  },
  'VA BRI': {
    channel_midtrans: ['bri_va'],
    instruksi: 'Bayar nomor BRIVA melalui BRImo, ATM BRI, atau Midtrans Simulator.',
    kode_bayar: '88810011241023'
  },
  'VA BNI': {
    channel_midtrans: ['bni_va'],
    instruksi: 'Bayar nomor VA BNI melalui BNI Mobile Banking, ATM BNI, atau Midtrans Simulator.',
    kode_bayar: '98801011241023'
  },
  'VA Mandiri': {
    channel_midtrans: ['echannel'],
    instruksi: "Bayar kode tagihan melalui Livin' by Mandiri atau Midtrans Simulator.",
    kode_bayar: '70012-11241023'
  },
  'VA Permata': {
    channel_midtrans: ['permata_va'],
    instruksi: 'Bayar nomor VA Permata melalui PermataMobile X atau Midtrans Simulator.',
    kode_bayar: '85620011241023'
  },
  'VA BSI': {
    channel_midtrans: ['bsi_va'],
    instruksi: 'Bayar nomor VA BSI melalui BSI Mobile atau Midtrans Simulator.',
    kode_bayar: '90012011241023'
  }
}

const MIDTRANS_SNAP_SANDBOX_URL = 'https://app.sandbox.midtrans.com/snap/v1/transactions'
const MIDTRANS_SNAP_JS_URL = 'https://app.sandbox.midtrans.com/snap/snap.js'
const MIDTRANS_SIMULATOR_URL = 'https://simulator.sandbox.midtrans.com/'

function bacaEnv(nama) {
  const dariNetlify = typeof Netlify !== 'undefined' && Netlify.env ? Netlify.env.get(nama) : ''
  return (dariNetlify || process.env?.[nama] || '').trim()
}

function responJson(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json; charset=utf-8' }
  })
}

export default async (req) => {
  if (req.method !== 'POST') {
    return responJson({ ok: false, pesan: 'Method not allowed.' }, 405)
  }

  let body = {}
  try {
    body = await req.json()
  } catch {
    body = {}
  }

  const paketId = String(body?.paket_id || 'bulanan').trim().toLowerCase()
  const metode = String(body?.metode || 'QRIS').trim()
  const paket = KATALOG_PAKET[paketId]
  const metodeInfo = METODE_SANDBOX[metode]

  if (!paket) {
    return responJson({ ok: false, pesan: 'Paket langganan tidak valid (pilih bulanan atau tahunan).' }, 400)
  }
  if (!metodeInfo) {
    return responJson({ ok: false, pesan: 'Metode pembayaran sandbox tidak didukung.' }, 400)
  }

  const orderId =
    'RESTORA-SB-' +
    new Date().toISOString().replace(/\D/g, '').slice(0, 14) +
    '-' +
    Math.random().toString(16).slice(2, 6).toUpperCase()

  const serverKey = bacaEnv('MIDTRANS_SERVER_KEY')
  const clientKey = bacaEnv('MIDTRANS_CLIENT_KEY')

  let modeGateway = 'sandbox_simulator'
  let snapToken = ''
  let redirectUrl = ''
  let gatewayNote = ''

  if (serverKey && clientKey) {
    try {
      const auth = btoa(`${serverKey}:`)
      const snapRes = await fetch(MIDTRANS_SNAP_SANDBOX_URL, {
        method: 'POST',
        headers: {
          Accept: 'application/json',
          'Content-Type': 'application/json',
          Authorization: `Basic ${auth}`
        },
        body: JSON.stringify({
          transaction_details: {
            order_id: orderId,
            gross_amount: paket.harga
          },
          item_details: [
            {
              id: `RESTORA-${paket.id.toUpperCase()}`,
              price: paket.harga,
              quantity: 1,
              name: paket.nama
            }
          ],
          customer_details: {
            first_name: 'Pemilik ReStora',
            email: 'owner@restora.local'
          },
          enabled_payments: metodeInfo.channel_midtrans
        })
      })

      if (snapRes.ok) {
        const snapData = await snapRes.json()
        if (snapData?.token) {
          modeGateway = 'midtrans_snap_sandbox'
          snapToken = snapData.token
          redirectUrl = snapData.redirect_url || ''
        }
      } else {
        gatewayNote = `Midtrans Sandbox HTTP ${snapRes.status}`
      }
    } catch {
      gatewayNote = 'Gagal menghubungi Midtrans Sandbox'
    }
  }

  return responJson(
    {
      ok: true,
      environment: 'sandbox',
      mode: modeGateway,
      order_id: orderId,
      status: 'pending',
      paket: paket.nama,
      paket_id: paket.id,
      harga: paket.harga,
      durasi_hari: paket.durasi_hari,
      metode,
      kode_bayar: metodeInfo.kode_bayar,
      instruksi: metodeInfo.instruksi,
      snap_token: snapToken,
      redirect_url: redirectUrl,
      client_key: modeGateway === 'midtrans_snap_sandbox' ? clientKey : '',
      snap_js_url: MIDTRANS_SNAP_JS_URL,
      simulator_url: MIDTRANS_SIMULATOR_URL,
      gateway_note: gatewayNote,
      pesan: `Tagihan Sandbox ${orderId} berhasil dibuat.`
    },
    201
  )
}
