require("firecast.lua")
local Retomar = require("retomar.dlua")
local Cores = require("cores.dlua")
local Palavras = require("palavras.dlua")
local Piscar = require("piscar.dlua")
local Previa = require("previa.dlua")
local Turno = require("turno.dlua")
local AutoNick = require("autonick.dlua")
local NPC = require("npc.dlua")
local Modelos = require("modelos.dlua")
local Logs = require("logs.dlua")
local Notas = require("notas.dlua")
local Som = require("som.dlua")
local ChatInfo = require("chatinfo.dlua")
require("tokens.dlua") -- botoes "Meu token" e "Aura" nos mapas
require("mapa.dlua")   -- botoes "Condicoes" e "AoE" nos mapas

local AJUDA = {
	{comando = "/fc", descricao = "Lista os comandos do Firecast Plus."},
	{comando = "/cores", descricao = "Cores, fonte, tamanho do chat e skins do Firecast (também no botão da barra do chat)."},
	{comando = "/autonick", descricao = "Troca automaticamente o nick (e personificação) ao mudar o personagem ativo na mesa."},
	{comando = "/npc", descricao = "Salva NPCs da mesa e troca a personificação do chat com 1 clique."},
	{comando = "/modelos", descricao = "Falas prontas e macros Talemark (mensagem, ação ou narração) em 1 clique."},
	{comando = "/log", descricao = "Pesquisa e exporta o histórico do chat em texto ou Markdown."},
	{comando = "/notas", descricao = "Bloco de notas rápido salvo automaticamente por mesa."},
	{comando = "/som", descricao = "Soundboard rápido com upload para o FireDrive."},
	{comando = "/beep", descricao = "Palavras que tocam um beep quando alguém escreve (também na barra do chat)."},
	{comando = "Mapa: Firecast Plus", descricao = "Botões no mapa: Meu token, Remover, Aura (5 estilos), Condições e AoE."},
	{comando = "/piscar", descricao = "Escolhe por mesa e por aba quem faz o ícone piscar na barra de tarefas."},
	{comando = "/previa", descricao = "Liga/desliga a prévia de imagens e vídeos do YouTube no chat."},
	{comando = "/retomar", descricao = "Gerencia a retomada manual das salas salvas."},
	{comando = "/turno", descricao = "Rastreador de turno com rodadas e condições com contagem regressiva."},
	{comando = "/multi N rolagem [texto]", descricao = "Rola a mesma rolagem N vezes. Ex: /multi 3 1d20+5 ataque"},
	{comando = "/sorteio [texto]", descricao = "Sorteia um jogador ativo da mesa (ignora espectadores) e anuncia no chat."},
	{comando = "/timer segundos [texto]", descricao = "Lembrete local com beep depois de X segundos (use /timer cancelar para parar)."},
}

local timerGen = 0

local function aparar(s)
	return (tostring(s or ""):gsub("^%s+", ""):gsub("%s+$", ""))
end

local function comandoAjuda(chat)
	chat:escrever("Comandos:")
	for _, a in ipairs(AJUDA) do
		chat:escrever("  " .. a.comando .. " - " .. a.descricao)
	end
end

local function comandoMulti(chat, p)
	local n, rolagem, texto = p:match("^(%d+)%s+(%S+)%s*(.*)$")
	n = tonumber(n)
	if n == nil or n < 1 or n > 20 then
		chat:escrever("Uso: /multi N rolagem [texto] (N de 1 a 20)")
		return
	end
	for i = 1, n do
		chat:rolarDados(rolagem, aparar(texto .. " #" .. i))
	end
end

local function comandoSorteio(chat, mesa, p)
	local ativos, todos = {}, {}
	for _, j in ipairs(mesa.jogadores or {}) do
		local nome = ChatInfo.nick(j)
		if nome ~= "" then
			todos[#todos + 1] = nome
			if not j.isEspectador then ativos[#ativos + 1] = nome end
		end
	end
	local lista = (#ativos > 0) and ativos or todos
	if #lista == 0 then
		chat:escrever("Ninguem na mesa para sortear.")
		return
	end
	local msg = "Sorteado: " .. lista[math.random(#lista)]
	if p ~= "" then msg = msg .. " (" .. p .. ")" end
	chat:enviarMensagem(msg)
end

local function comandoTimer(chat, p)
	if string.lower(p) == "cancelar" then
		timerGen = timerGen + 1
		chat:escrever("Timer(s) cancelado(s).")
		return
	end
	local seg, texto = p:match("^(%d+)%s*(.*)$")
	seg = tonumber(seg)
	if seg == nil or seg < 1 or seg > 86400 then
		chat:escrever("Uso: /timer segundos [texto] (1 a 86400) ou /timer cancelar")
		return
	end
	if texto == "" then texto = "Tempo esgotado!" end
	local gen = timerGen
	chat:escrever("Timer de " .. seg .. "s iniciado.")
	setTimeout(function()
		if gen ~= timerGen then return end
		Palavras.tocar(chat, true)
		pcall(function() chat:escrever("⏰ " .. texto) end)
	end, seg * 1000)
end

Firecast.Messaging.listen("HandleChatCommand", function(message)
	local mesa = message.mesa
	if mesa == nil then return end
	local chat = message.chat or mesa.activeChat
	local cmd = string.lower(tostring(message.comando or ""))
	local p = aparar(message.parametro)

	if cmd == "fc" then
		comandoAjuda(chat)
	elseif cmd == "cores" then
		Cores.abrir()
	elseif cmd == "autonick" then
		AutoNick.abrir(mesa)
	elseif cmd == "npc" then
		NPC.abrir(mesa)
	elseif cmd == "modelos" then
		Modelos.abrir(mesa)
	elseif cmd == "log" then
		Logs.abrir(mesa, chat)
	elseif cmd == "notas" then
		Notas.abrir(mesa)
	elseif cmd == "som" then
		Som.abrir()
	elseif cmd == "beep" then
		Palavras.abrir()
	elseif cmd == "piscar" then
		Piscar.abrir()
	elseif cmd == "previa" then
		Previa.abrir()
	elseif cmd == "retomar" then
		Retomar.abrir()
	elseif cmd == "turno" then
		Turno.abrir(mesa)
	elseif cmd == "multi" then
		comandoMulti(chat, p)
	elseif cmd == "sorteio" then
		comandoSorteio(chat, mesa, p)
	elseif cmd == "timer" then
		comandoTimer(chat, p)
	else
		return
	end
	message.response = {handled = true}
end)

Firecast.Messaging.listen("ListChatCommands", function(message)
	message.response = AJUDA
end)

Firecast.registerChatToolButton({
	hint = "Cores e fonte do Firecast (Firecast Plus)",
	icon = "/icons/cores.png",
	group = "fcplus",
	callback = function() Cores.abrir() end,
})

Firecast.registerChatToolButton({
	hint = "Beep por palavra (Firecast Plus)",
	icon = "/icons/beep.png",
	group = "fcplus",
	callback = function() Palavras.abrir() end,
})

Firecast.registerChatToolButton({
	hint = "Piscar na barra de tarefas (Firecast Plus)",
	icon = "/icons/piscar.png",
	group = "fcplus",
	callback = function() Piscar.abrir() end,
})

Firecast.registerChatToolButton({
	hint = "Prévia de links (Firecast Plus)",
	icon = "/icons/previa.png",
	group = "fcplus",
	callback = function() Previa.abrir() end,
})
