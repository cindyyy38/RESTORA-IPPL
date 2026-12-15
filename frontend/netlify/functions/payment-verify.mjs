// ==============================================================================
// frontend/netlify/functions/payment-verify.mjs
// Endpoint: POST /api/payment/sandbox/verify (via _redirects -> /.netlify/functions/payment-verify)
// ==============================================================================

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

function formatTanggalBerlaku(durasiHari) {
  const bulan = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des']
  const tgl = new Date()
  tgl.setDate(tgl.getDate() + Number(durasiHari || 30))
  return `${String(tgl.getDate()).padStart(2, '0')} ${bulan[tgl.getMonth()]} ${tgl.getFullYear()}`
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

  const orderId = String(body?.order_id || '').trim()
  if (!orderId) {
    return responJson({ ok: false, pesan: 'Order ID wajib disertakan.' }, 400)
  }

  let statusAktual = String(body?.status_simulasi || '').trim().toLowerCase()
  const serverKey = bacaEnv('MIDTRANS_SERVER_KEY')

  if (body?.mode_gateway === 'midtrans_snap_sandbox' && !statusAktual && serverKey) {
    try {
      const auth = btoa(`${serverKey}:`)
      const statusRes = await fetch(
        `https://api.sandbox.midtrans.com/v2/${encodeURIComponent(orderId)}/status`,
        {
          headers: {
            Accept: 'application/json',
            Authorization: `Basic ${auth}`
          }
        }
      )
      if (statusRes.ok) {
        const remote = await statusRes.json()
        statusAktual = String(remote?.transaction_status || 'pending').toLowerCase()
      }
    } catch {
      return responJson({ ok: false, pesan: 'Gagal memeriksa status ke Midtrans Sandbox.' }, 502)
    }
  }

  if (!statusAktual) statusAktual = 'settlement'

  if (statusAktual === 'settlement' || statusAktual === 'capture') {
    const plan = {
      paket: body?.paket || 'ReStora Pro Bulanan',
      harga: Number(body?.harga || 49000),
      metode: body?.metode || 'QRIS',
      aktifSampai: formatTanggalBerlaku(body?.durasi_hari || 30),
      kodeInvoice: orderId,
      environment: 'Midtrans Sandbox'
    }
    return responJson({
      ok: true,
      is_pro: true,
      status: 'settlement',
      pro_plan: plan,
      pesan: 'Pembayaran Sandbox berhasil dikonfirmasi (Settlement). ReStora Pro aktif!'
    })
  }

  if (statusAktual === 'pending') {
    return responJson({
      ok: false,
      is_pro: false,
      status: 'pending',
      pesan: 'Pembayaran masih menunggu konfirmasi (Pending) di Midtrans Sandbox.'
    })
  }

  const pesanGagal =
    statusAktual === 'expire'
      ? 'Waktu pembayaran Sandbox telah kedaluwarsa (Expire).'
      : statusAktual === 'cancel'
        ? 'Transaksi pembayaran Sandbox dibatalkan (Cancel).'
        : 'Pembayaran ditolak oleh gateway Sandbox (Deny).'

  return responJson(
    {
      ok: false,
      is_pro: false,
      status: statusAktual,
      pesan: pesanGagal
    },
    400
  )
}
