// Função "equipe" (Supabase Edge Function): convidar, listar e remover acessos ao site de Aditivos.
// Só quem tem app_metadata.admin = true pode usar. A chave secreta fica aqui, nunca na página.
import { createClient } from "jsr:@supabase/supabase-js@2";

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const json = (b: unknown, s = 200) =>
  new Response(JSON.stringify(b), { status: s, headers: { ...cors, "Content-Type": "application/json" } });

const adm = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, {
  auth: { persistSession: false, autoRefreshToken: false },
});

function senhaProvisoria() {
  const a = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789";
  return "Adt-" + Array.from(crypto.getRandomValues(new Uint8Array(10)), (b) => a[b % a.length]).join("");
}

async function todosUsuarios() {
  const out = [];
  for (let page = 1; ; page++) {
    const { data, error } = await adm.auth.admin.listUsers({ page, perPage: 200 });
    if (error) throw error;
    out.push(...data.users);
    if (data.users.length < 200) break;
  }
  return out;
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  try {
    const token = (req.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
    const { data: { user }, error: ue } = await adm.auth.getUser(token);
    if (ue || !user) return json({ erro: "Sessão inválida. Saia e entre de novo." }, 401);
    if (user.app_metadata?.admin !== true) return json({ erro: "Só administradores podem gerenciar a equipe." }, 403);

    const body = await req.json().catch(() => ({}));
    const acao = String(body.acao || "");
    const email = String(body.email || "").trim().toLowerCase();
    const eu = (user.email || "").toLowerCase();
    const usuarios = await todosUsuarios();
    const porEmail = new Map(usuarios.map((u) => [(u.email || "").toLowerCase(), u]));

    if (acao === "listar") {
      const { data: aut, error } = await adm.from("autorizados").select("email");
      if (error) throw error;
      const autSet = new Set(aut.map((r) => String(r.email).toLowerCase()));
      const emails = new Set([...autSet, ...porEmail.keys()].filter(Boolean));
      const lista = [...emails].sort().map((e) => {
        const u = porEmail.get(e);
        return {
          email: e,
          autorizado: autSet.has(e),
          conta: !!u,
          admin: u?.app_metadata?.admin === true,
          ultimoAcesso: u?.last_sign_in_at || null,
          primeiroAcessoPendente: u?.user_metadata?.trocar_senha === true,
        };
      });
      return json({ lista, eu });
    }

    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return json({ erro: "E-mail inválido." }, 400);
    const u = porEmail.get(email);

    if (acao === "convidar") {
      const senha = senhaProvisoria();
      const admin = body.admin === true || u?.app_metadata?.admin === true;
      if (u) {
        const { error } = await adm.auth.admin.updateUserById(u.id, {
          password: senha, email_confirm: true,
          user_metadata: { ...u.user_metadata, trocar_senha: true },
          app_metadata: { ...u.app_metadata, admin },
        });
        if (error) throw error;
      } else {
        const { error } = await adm.auth.admin.createUser({
          email, password: senha, email_confirm: true,
          user_metadata: { trocar_senha: true }, app_metadata: { admin },
        });
        if (error) throw error;
      }
      const { error: ie } = await adm.from("autorizados").upsert({ email });
      if (ie) throw ie;
      return json({ ok: true, email, senha });
    }

    if (acao === "nova_senha") {
      if (!u) return json({ erro: "Essa pessoa ainda não tem acesso. Use Convidar." }, 404);
      const senha = senhaProvisoria();
      const { error } = await adm.auth.admin.updateUserById(u.id, {
        password: senha, user_metadata: { ...u.user_metadata, trocar_senha: true },
      });
      if (error) throw error;
      return json({ ok: true, email, senha });
    }

    if (acao === "admin") {
      if (!u) return json({ erro: "Essa pessoa ainda não tem acesso." }, 404);
      if (email === eu && body.valor !== true) return json({ erro: "Você não pode tirar o seu próprio acesso de administrador." }, 400);
      const { error } = await adm.auth.admin.updateUserById(u.id, { app_metadata: { ...u.app_metadata, admin: body.valor === true } });
      if (error) throw error;
      return json({ ok: true });
    }

    if (acao === "remover") {
      if (email === eu) return json({ erro: "Você não pode remover o seu próprio acesso." }, 400);
      const { error: de } = await adm.from("autorizados").delete().eq("email", email);
      if (de) throw de;
      if (u) {
        const { error } = await adm.auth.admin.deleteUser(u.id);
        if (error) throw error;
      }
      return json({ ok: true });
    }

    return json({ erro: "Ação desconhecida." }, 400);
  } catch (e) {
    return json({ erro: String((e as Error)?.message || e) }, 500);
  }
});
