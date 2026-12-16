// サイト全体にパスワードをかける（Cloudflare Pages Functions）
// ユーザー名とパスワードは Cloudflare に保存した SITE_USER / SITE_PASSWORD を使う
// アイコンとマスコットの画像、ホーム画面用の設定ファイルだけは、パスワードなしで読めるようにする
// （スマホがホーム画面のアイコンを取りに来るとき、パスワードを送ってくれないことがあるため。記事データは含まない）
const PUBLIC_PATHS = /^\/(assets\/[\w.-]+\.png|manifest\.webmanifest)$/;

export async function onRequest({ request, env, next }) {
  if (PUBLIC_PATHS.test(new URL(request.url).pathname)) return next();
  const expected = "Basic " + btoa(unescape(encodeURIComponent(`${env.SITE_USER}:${env.SITE_PASSWORD}`)));
  const given = request.headers.get("Authorization") || "";
  if (!env.SITE_USER || !env.SITE_PASSWORD || !safeEqual(given, expected)) {
    return new Response("ログインが必要です。", {
      status: 401,
      headers: {
        "WWW-Authenticate": 'Basic realm="IT News Calendar", charset="UTF-8"',
        "Content-Type": "text/plain; charset=utf-8",
        "X-Robots-Tag": "noindex, nofollow",
      },
    });
  }
  const res = await next();
  const out = new Response(res.body, res);
  out.headers.set("X-Robots-Tag", "noindex, nofollow");   // 検索エンジンに載せない
  out.headers.set("Cache-Control", "private, no-store");
  return out;
}

// 文字列を、一致するまでの時間で中身を推測されないように比べる
function safeEqual(a, b) {
  if (a.length !== b.length) return false;
  let r = 0;
  for (let i = 0; i < a.length; i++) r |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return r === 0;
}
