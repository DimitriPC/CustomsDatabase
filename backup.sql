--
-- PostgreSQL database dump
--

\restrict H78RgaQXDRoMVhjkqbyzbA5fkJC3YxOUr2yb25HktLJvHwUBfmytdK57sLzrMEH

-- Dumped from database version 16.12 (Debian 16.12-1.pgdg13+1)
-- Dumped by pg_dump version 16.12 (Debian 16.12-1.pgdg13+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: teamside; Type: TYPE; Schema: public; Owner: dimitri
--

CREATE TYPE public.teamside AS ENUM (
    'HOME',
    'AWAY'
);


ALTER TYPE public.teamside OWNER TO dimitri;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: alembic_version; Type: TABLE; Schema: public; Owner: dimitri
--

CREATE TABLE public.alembic_version (
    version_num character varying(32) NOT NULL
);


ALTER TABLE public.alembic_version OWNER TO dimitri;

--
-- Name: game; Type: TABLE; Schema: public; Owner: dimitri
--

CREATE TABLE public.game (
    game_id integer NOT NULL,
    first_to integer NOT NULL,
    r6_map character varying NOT NULL,
    photo_url character varying,
    match_id integer NOT NULL,
    home_team_id integer NOT NULL,
    away_team_id integer NOT NULL,
    score_home_team integer,
    score_away_team integer,
    winner_team_id integer
);


ALTER TABLE public.game OWNER TO dimitri;

--
-- Name: game_game_id_seq; Type: SEQUENCE; Schema: public; Owner: dimitri
--

CREATE SEQUENCE public.game_game_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.game_game_id_seq OWNER TO dimitri;

--
-- Name: game_game_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: dimitri
--

ALTER SEQUENCE public.game_game_id_seq OWNED BY public.game.game_id;


--
-- Name: game_participant_stats; Type: TABLE; Schema: public; Owner: dimitri
--

CREATE TABLE public.game_participant_stats (
    participant_stats_id integer NOT NULL,
    match_participant_id integer NOT NULL,
    game_id integer NOT NULL,
    kills integer,
    assists integer,
    deaths integer,
    score integer,
    "position" integer
);


ALTER TABLE public.game_participant_stats OWNER TO dimitri;

--
-- Name: game_participant_stats_participant_stats_id_seq; Type: SEQUENCE; Schema: public; Owner: dimitri
--

CREATE SEQUENCE public.game_participant_stats_participant_stats_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.game_participant_stats_participant_stats_id_seq OWNER TO dimitri;

--
-- Name: game_participant_stats_participant_stats_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: dimitri
--

ALTER SEQUENCE public.game_participant_stats_participant_stats_id_seq OWNED BY public.game_participant_stats.participant_stats_id;


--
-- Name: match; Type: TABLE; Schema: public; Owner: dimitri
--

CREATE TABLE public.match (
    match_id integer NOT NULL,
    creator integer NOT NULL,
    first_to integer NOT NULL,
    date_match timestamp without time zone,
    status character varying NOT NULL,
    description character varying
);


ALTER TABLE public.match OWNER TO dimitri;

--
-- Name: match_match_id_seq; Type: SEQUENCE; Schema: public; Owner: dimitri
--

CREATE SEQUENCE public.match_match_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.match_match_id_seq OWNER TO dimitri;

--
-- Name: match_match_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: dimitri
--

ALTER SEQUENCE public.match_match_id_seq OWNED BY public.match.match_id;


--
-- Name: team; Type: TABLE; Schema: public; Owner: dimitri
--

CREATE TABLE public.team (
    match_team_id integer NOT NULL,
    match_id integer NOT NULL,
    score integer DEFAULT 0 NOT NULL,
    side public.teamside NOT NULL
);


ALTER TABLE public.team OWNER TO dimitri;

--
-- Name: team_match_team_id_seq; Type: SEQUENCE; Schema: public; Owner: dimitri
--

CREATE SEQUENCE public.team_match_team_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.team_match_team_id_seq OWNER TO dimitri;

--
-- Name: team_match_team_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: dimitri
--

ALTER SEQUENCE public.team_match_team_id_seq OWNED BY public.team.match_team_id;


--
-- Name: team_player; Type: TABLE; Schema: public; Owner: dimitri
--

CREATE TABLE public.team_player (
    match_participant_id integer NOT NULL,
    match_team_id integer NOT NULL,
    user_id integer NOT NULL
);


ALTER TABLE public.team_player OWNER TO dimitri;

--
-- Name: team_player_match_participant_id_seq; Type: SEQUENCE; Schema: public; Owner: dimitri
--

CREATE SEQUENCE public.team_player_match_participant_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.team_player_match_participant_id_seq OWNER TO dimitri;

--
-- Name: team_player_match_participant_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: dimitri
--

ALTER SEQUENCE public.team_player_match_participant_id_seq OWNED BY public.team_player.match_participant_id;


--
-- Name: user; Type: TABLE; Schema: public; Owner: dimitri
--

CREATE TABLE public."user" (
    user_id integer NOT NULL,
    username character varying NOT NULL,
    real_name character varying NOT NULL,
    password character varying(255),
    is_admin boolean NOT NULL,
    wins integer,
    losses integer,
    mu double precision DEFAULT '25'::double precision NOT NULL,
    sigma double precision DEFAULT '8.333'::double precision NOT NULL,
    games integer
);


ALTER TABLE public."user" OWNER TO dimitri;

--
-- Name: user_user_id_seq; Type: SEQUENCE; Schema: public; Owner: dimitri
--

CREATE SEQUENCE public.user_user_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.user_user_id_seq OWNER TO dimitri;

--
-- Name: user_user_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: dimitri
--

ALTER SEQUENCE public.user_user_id_seq OWNED BY public."user".user_id;


--
-- Name: game game_id; Type: DEFAULT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.game ALTER COLUMN game_id SET DEFAULT nextval('public.game_game_id_seq'::regclass);


--
-- Name: game_participant_stats participant_stats_id; Type: DEFAULT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.game_participant_stats ALTER COLUMN participant_stats_id SET DEFAULT nextval('public.game_participant_stats_participant_stats_id_seq'::regclass);


--
-- Name: match match_id; Type: DEFAULT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.match ALTER COLUMN match_id SET DEFAULT nextval('public.match_match_id_seq'::regclass);


--
-- Name: team match_team_id; Type: DEFAULT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.team ALTER COLUMN match_team_id SET DEFAULT nextval('public.team_match_team_id_seq'::regclass);


--
-- Name: team_player match_participant_id; Type: DEFAULT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.team_player ALTER COLUMN match_participant_id SET DEFAULT nextval('public.team_player_match_participant_id_seq'::regclass);


--
-- Name: user user_id; Type: DEFAULT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public."user" ALTER COLUMN user_id SET DEFAULT nextval('public.user_user_id_seq'::regclass);


--
-- Data for Name: alembic_version; Type: TABLE DATA; Schema: public; Owner: dimitri
--

COPY public.alembic_version (version_num) FROM stdin;
d87d59102543
\.


--
-- Data for Name: game; Type: TABLE DATA; Schema: public; Owner: dimitri
--

COPY public.game (game_id, first_to, r6_map, photo_url, match_id, home_team_id, away_team_id, score_home_team, score_away_team, winner_team_id) FROM stdin;
8	4	Border	7/rankingr6.jpeg	7	13	14	5	3	13
9	2	Kanal	7/IMG_3910.JPG	7	14	13	2	4	13
10	4	Oregon	8/IMG_3912.JPG	8	16	15	4	2	16
11	4	Club House	9/IMG_3913.JPG	9	17	18	3	5	18
12	4	Oregon	11/IMG_3922.jpg	11	21	22	2	4	22
13	4	Club House	11/IMG_3923.jpeg	11	22	21	2	4	21
14	4	Kanal	11/IMG_3924.jpeg	11	21	22	5	4	21
47	4	Club House	12/IMG_3917.JPG	12	24	23	0	4	23
48	4	Oregon	12/IMG_3920.JPG	12	24	23	3	5	23
49	4	Oregon	13/IMG_3925.jpeg	13	25	26	4	5	26
50	4	Coastline	14/IMG_3926.jpeg	14	27	28	3	5	28
51	4	Clubhouse	10/IMG_3918.jpeg	10	19	20	4	0	19
52	4	Oregon	10/IMG_3919.jpeg	10	20	19	4	1	20
53	4	Oregon	15/IMG_3927.jpeg	15	29	30	5	4	29
54	4	Chalet	16/IMG_3939.jpeg	16	31	32	5	3	31
55	4	Oregon	16/IMG_3940.jpeg	16	32	31	2	4	31
56	4	Outback	17/IMG_3946.jpg	17	33	34	4	1	33
57	4	Bank	18/IMG_3947.jpg	18	35	36	4	2	35
58	4	Oregon	19/IMG_3948.jpg	19	37	38	4	0	37
59	4	Club House	20/IMG_3949.jpg	20	39	40	4	1	39
60	4	Coastline	21/IMG_3950.jpg	21	41	42	3	5	42
61	4	Kafe Dostoyevsky	22/IMG_3951.jpg	22	43	44	4	2	43
63	4	Chalet	24/IMG_3959.JPG	24	47	48	1	4	48
62	4	Club House	23/IMG_3958.JPG	23	46	45	1	4	45
64	4	Nighthaven	25/IMG_3967.JPG	25	49	50	1	4	50
65	4	Coastline	26/IMG_3968.JPG	26	51	52	4	1	51
66	4	Club House	27/IMG_3969.JPG	27	53	54	5	3	53
67	4	Oregon	28/IMG_3977.JPG	28	55	56	5	3	55
68	4	Club House	29/IMG_3978.JPG	29	57	58	1	4	58
71	4	Bank	31/IMG_3979.JPG	31	61	62	2	4	62
72	4	Kanal	31/IMG_3980.JPG	31	61	62	2	4	62
73	4	Club House	32/IMG_3986.JPG	32	63	64	4	0	63
74	4	Chalet	33/IMG_3987.JPG	33	65	66	5	3	65
75	4	Kafe Dostoyevsky	34/IMG_3990.jpeg	34	67	68	4	2	67
76	4	Oregon	35/IMG_3991.jpeg	35	69	70	0	4	70
78	4	Oregon	36/IMG_3997.jpeg	36	71	72	4	2	71
79	4	Club House	37/IMG_3998.jpeg	37	73	74	4	1	73
81	4	Club House	40/IMG_4002.JPG	40	79	80	1	4	80
82	4	Coastline	43/IMG_0607.jpeg	43	85	86	4	0	85
83	4	Oregon	44/IMG_4008.jpeg	44	87	88	1	4	88
85	4	Club House	46/IMG_4009.jpeg	46	91	92	4	2	91
86	4	Kanal	46/IMG_4010.jpeg	46	91	92	5	3	91
\.


--
-- Data for Name: game_participant_stats; Type: TABLE DATA; Schema: public; Owner: dimitri
--

COPY public.game_participant_stats (participant_stats_id, match_participant_id, game_id, kills, assists, deaths, score, "position") FROM stdin;
\.


--
-- Data for Name: match; Type: TABLE DATA; Schema: public; Owner: dimitri
--

COPY public.match (match_id, creator, first_to, date_match, status, description) FROM stdin;
7	1	2	2026-03-03 00:00:00	completed	\N
8	1	1	2026-03-04 00:00:00	completed	premier match gelo in ft1
9	1	1	2026-03-04 00:00:00	completed	deuxieme game dimi sub in pr gelo ft1
11	1	2	2026-03-07 00:00:00	completed	\N
12	1	2	2026-03-06 00:00:00	completed	\N
13	1	1	2026-03-08 00:00:00	completed	\N
14	1	1	2026-03-08 00:00:00	completed	\N
16	1	2	2026-03-10 00:00:00	completed	\N
17	1	1	2026-03-10 00:00:00	completed	Premier match soiree
18	1	1	2026-03-10 00:00:00	completed	2e match soiree
19	1	1	2026-03-10 00:00:00	completed	3e match soiree
20	1	1	2026-03-10 00:00:00	completed	4e match soiree
21	1	1	2026-03-12 00:00:00	completed	5e match soiree
22	1	1	2026-03-10 00:00:00	completed	Dernier match soiree
23	1	1	2026-03-13 00:00:00	completed	Premier match soiree
24	1	1	2026-03-13 00:00:00	completed	2e match soiree
25	1	1	2026-03-14 00:00:00	completed	Premier match soiree
26	1	1	2026-03-14 00:00:00	completed	2e match soiree
27	1	1	2026-03-14 00:00:00	completed	Dernier match soiree
28	1	1	2026-03-17 00:00:00	completed	Premier match soiree
29	1	1	2026-03-17 00:00:00	completed	2e match soiree
31	1	2	2026-03-18 00:00:00	completed	dernier match 2 de 3
10	1	2	2026-02-28 00:00:00	completed	\N
15	1	2	2026-02-28 00:00:00	completed	\N
32	1	1	2026-03-18 00:00:00	completed	Premier match soiree
33	1	1	2026-03-18 00:00:00	completed	2e match soiree
34	1	1	2026-03-18 00:00:00	completed	3e partie soiree
35	1	1	2026-03-18 00:00:00	completed	Derniere partie soiree
36	1	1	2026-03-19 00:00:00	completed	Premier match soiree
37	1	1	2026-03-19 00:00:00	completed	Dernier match soiree
40	1	1	2026-03-20 00:00:00	completed	Premier match soiree
43	1	1	2026-03-20 00:00:00	completed	Dernier match soiree
44	1	1	2026-03-22 00:00:00	completed	Premier match soiree
46	1	2	2026-03-22 00:00:00	completed	2e match
\.


--
-- Data for Name: team; Type: TABLE DATA; Schema: public; Owner: dimitri
--

COPY public.team (match_team_id, match_id, score, side) FROM stdin;
14	7	0	AWAY
15	8	0	HOME
17	9	0	HOME
13	7	2	HOME
16	8	1	AWAY
18	9	1	AWAY
22	11	1	AWAY
21	11	2	HOME
24	12	0	AWAY
23	12	2	HOME
25	13	0	HOME
26	13	1	AWAY
27	14	0	HOME
28	14	1	AWAY
19	10	1	HOME
20	10	1	AWAY
30	15	0	AWAY
29	15	1	HOME
32	16	0	AWAY
31	16	2	HOME
34	17	0	AWAY
36	18	0	AWAY
38	19	0	AWAY
40	20	0	AWAY
41	21	0	HOME
44	22	0	AWAY
33	17	1	HOME
35	18	1	HOME
37	19	1	HOME
39	20	1	HOME
42	21	1	AWAY
43	22	1	HOME
47	24	0	HOME
48	24	1	AWAY
46	23	0	HOME
45	23	1	AWAY
49	25	0	HOME
50	25	1	AWAY
52	26	0	AWAY
51	26	1	HOME
54	27	0	AWAY
53	27	1	HOME
56	28	0	AWAY
55	28	1	HOME
57	29	0	HOME
58	29	1	AWAY
61	31	0	HOME
62	31	2	AWAY
64	32	0	AWAY
63	32	1	HOME
66	33	0	AWAY
65	33	1	HOME
68	34	0	AWAY
67	34	1	HOME
69	35	0	HOME
70	35	1	AWAY
72	36	0	AWAY
71	36	1	HOME
74	37	0	AWAY
73	37	1	HOME
79	40	0	HOME
80	40	1	AWAY
85	43	0	HOME
86	43	0	AWAY
87	44	0	HOME
88	44	0	AWAY
91	46	0	HOME
92	46	0	AWAY
\.


--
-- Data for Name: team_player; Type: TABLE DATA; Schema: public; Owner: dimitri
--

COPY public.team_player (match_participant_id, match_team_id, user_id) FROM stdin;
29	13	10
30	13	7
31	13	13
32	13	11
33	13	3
34	14	6
35	14	9
36	14	5
37	14	4
38	14	12
39	15	13
40	15	7
41	15	16
42	15	11
43	15	17
44	16	6
45	16	5
46	16	15
47	16	12
48	16	4
49	17	13
50	17	7
51	17	1
52	17	11
53	17	16
54	18	6
55	18	5
56	18	4
57	18	15
58	18	12
59	19	6
60	19	3
61	19	7
62	19	18
63	19	16
64	20	11
65	20	21
66	20	19
67	20	4
68	20	14
69	21	13
70	21	11
71	21	5
72	21	1
73	21	21
74	22	6
75	22	22
76	22	15
77	22	7
78	22	12
79	23	3
80	23	7
81	23	5
82	23	15
83	23	10
84	24	6
85	24	13
86	24	21
87	24	1
88	24	12
89	25	5
90	25	11
91	25	1
92	25	16
93	25	17
94	26	3
95	26	15
96	26	8
97	26	9
98	26	7
99	27	5
100	27	11
101	27	7
102	27	8
103	28	13
104	28	3
105	28	1
106	28	9
107	29	21
108	29	19
109	29	11
110	29	4
111	29	14
112	30	6
113	30	7
114	30	3
115	30	18
116	30	12
117	31	11
118	31	5
119	31	13
120	31	3
121	31	1
122	32	6
123	32	21
124	32	7
125	32	16
126	32	12
127	33	11
128	33	6
129	33	7
130	33	13
131	33	16
132	34	3
133	34	10
134	34	5
135	34	9
136	34	21
137	35	11
138	35	13
139	35	5
140	35	21
141	35	7
142	36	6
143	36	3
144	36	10
145	36	9
146	36	16
147	37	7
148	37	5
149	37	10
150	37	9
151	37	6
152	38	21
153	38	11
154	38	3
155	38	13
156	38	16
157	39	11
158	39	6
159	39	3
160	39	7
161	39	5
162	40	10
163	40	13
164	40	1
165	40	8
166	40	21
167	41	6
168	41	7
169	41	11
170	41	15
171	41	1
172	42	10
173	42	13
174	42	5
175	42	21
176	42	3
177	43	5
178	43	3
179	43	19
180	43	13
181	43	21
182	44	6
183	44	11
184	44	7
185	44	15
186	45	6
187	45	3
188	45	21
189	45	11
190	45	12
191	46	7
192	46	5
193	46	13
194	46	9
195	46	15
196	47	15
197	47	3
198	47	6
199	47	9
200	47	12
201	48	5
202	48	13
203	48	11
204	48	7
205	48	21
206	49	18
207	49	6
208	49	13
209	49	15
210	49	16
211	50	11
212	50	7
213	50	3
214	50	5
215	50	31
216	51	6
217	51	3
218	51	5
219	51	15
220	51	16
221	52	11
222	52	13
223	52	18
224	52	7
225	52	31
226	53	6
227	53	18
228	53	5
229	53	7
230	53	31
231	54	11
232	54	3
233	54	13
234	54	15
235	54	1
236	55	3
237	55	5
238	55	9
239	55	1
240	56	13
241	56	11
242	56	8
243	56	16
244	57	5
245	57	8
246	57	3
247	57	1
248	57	16
249	58	6
250	58	11
251	58	13
252	58	9
253	58	12
263	61	11
264	61	4
265	61	3
266	61	1
267	61	16
268	62	6
269	62	5
270	62	13
271	62	12
272	63	8
273	63	6
274	63	11
275	63	7
276	63	12
277	64	16
278	64	9
279	64	5
280	64	4
281	64	13
282	65	5
283	65	11
284	65	9
285	65	4
286	65	16
287	66	6
288	66	1
289	66	13
290	66	8
291	66	12
292	67	6
293	67	13
294	67	21
295	67	4
296	67	16
297	68	11
298	68	9
299	68	8
300	68	5
301	68	19
302	69	5
303	69	19
304	69	8
305	69	9
306	69	11
307	70	6
308	70	3
309	70	4
310	70	21
311	70	13
312	71	3
313	71	13
314	71	7
315	71	11
316	71	9
317	72	6
318	72	5
319	72	21
320	72	14
321	72	12
322	73	21
323	73	5
324	73	11
325	73	13
326	73	14
327	74	6
328	74	7
329	74	3
330	74	9
331	74	12
352	79	3
353	79	9
354	79	21
355	79	4
356	79	18
357	80	11
358	80	5
359	80	7
360	80	15
361	80	16
382	85	11
383	85	21
384	85	4
385	85	18
386	85	15
387	86	5
388	86	3
389	86	7
390	86	9
391	86	16
392	87	9
393	87	16
394	87	5
395	87	17
396	87	11
397	88	6
398	88	13
399	88	1
400	88	3
401	88	8
412	91	5
413	91	3
414	91	8
415	91	9
416	91	17
417	92	6
418	92	13
419	92	1
420	92	16
421	92	12
\.


--
-- Data for Name: user; Type: TABLE DATA; Schema: public; Owner: dimitri
--

COPY public."user" (user_id, username, real_name, password, is_admin, wins, losses, mu, sigma, games) FROM stdin;
22	Mezzfly	Mezzfly	$2b$12$IVJQsHwdZACdfLkJqOeOdeBShZU.jByobEZeJAY/bdWah8mzvD.cG	f	1	2	21.729273303288902	7.648899187419911	3
10	stiven_arsene	Arsene	$2b$12$1Ye0n79hLmb/CWKAi5wXX.I2xyjbnkQ4zeQBDzcYOi0/bLugCPDNO	f	6	3	27.703599606416798	6.518192113727106	9
31	Capiitao	Mm	$2b$12$nGs4VeM9EI32EeyYWYlSYuMXAlV39A7S7065splsZLniBQQHoPla6	f	2	1	26.458124099428932	7.452842693758267	3
19	XxM3RKSM3NxX	Jason	$2b$12$qprcG/snCtPA/mbyp4uneOdA69OYX/ajOs2F8xyAXxRsKm00mqQQO	f	3	3	23.615516594739198	6.990371937088911	6
14	YoungMula10	Robi	$2b$12$X2mQOFfDQhtA8vwjoTUxGugGDaNbpPtT7acc0qquMWoO7NIJO/.9q	f	3	2	25.043088775534677	6.941005025930201	5
4	youpro1015	Youpro	$2b$12$SeaOAWLnpjrVmQUNQPnNcO7DZe7rdc.uuyLySy8ctmdEyZf3m9Kuu	f	8	7	26.728004748641045	5.566280839793045	15
7	iLuvUrSister777	Diego	$2b$12$4oylaqHXoxc9RUbkFezKXOFqwbj.JfRNmbfGw1cLZiWZC5aGO8rVK	f	17	15	26.72854257365967	4.587043351167894	32
15	Pedrinho_3747	Mateo	$2b$12$7js5dDO3ymZUXRidpU4KeOKPfWFJz6VmBrKdzoFvblFpy5p4BqLB6	f	9	8	26.46564115828336	5.591905066833342	17
18	klok0674	Leandro	$2b$12$SqTb0KiHezL5VjlgrZAZ/O7Qxm3i01VQIIJbAHMvlm1cPd39sp926	f	3	5	22.458376819184142	6.455555741337284	8
21	Mochillla	Micho	$2b$12$uq8sPk4lRNAgPsDgnBcEHuWNe6dY5UQkl8GXrK.l5TmJtnaMW8bTK	f	13	11	26.53124010339926	4.9772149405085715	24
11	Mickimbert	Mick	$2b$12$rpcr9dMlEHcwWn/i5M4KUeayP3wFjY85SD/Bz3OpfMEK3g1gXUAii	f	21	17	28.431304519731103	4.17852070862002	38
1	Dimi_pc	Dimi	$2b$12$Qk9tDGnDRUuqwD2.xmwK4Oi0QhGaPWbYcTlcdD1krdU3za1/0Uhgm	t	7	14	14.792147769612361	5.12316734098744	21
3	Bxuyne17	Anthony	$2b$12$ZqwknKzvvYy5DXPAzDjjCOahn9X2wx22f7mnbUAg5x2Q3YJ2Z8kna	f	21	13	29.206340544128032	4.344953256729343	34
5	lolo_2727	Lohane👌🏾	$2b$12$Fsac4FAaTjj8LAS2muE1UuFjzMtTsJI2tF3f6.YWVlvBQFQkGjtQ6	f	25	14	33.43698029783565	4.1316063973999215	39
6	supergremlin	Adel	$2b$12$QDIe/BIIhcTiMY0LJ1ExqOrvkXjgLQztFIGgX3JnlUt7T6JW6cZ7y	f	17	20	28.50681990996876	4.253148380878416	37
8	gabjp156	Gab	$2b$12$hNCUVhmFTS28fV1aHawvP.PBGlMrsbzqlSfhKE.jbjWp.IhwhK4DK	f	5	7	18.963881182365608	5.758983225721268	12
9	closebasilik37	Dono	$2b$12$J4RQK3dhqW5r5cx2kES9Ju94LOTVChyNeh9.zJLnZcg0pOMZ3gACi	f	9	13	19.938347185936106	4.837889844317227	22
12	tNt-MoMo-NsTeR	Momo	$2b$12$FO4ow.pnpl2YcGrTrWPabeJRJeb9Ot1F0t0MCtrBiiIjb96sC683a	f	8	15	21.273128055586653	5.017295997421508	23
13	Zxki_674	Zakaria	$2b$12$htlUjQEfXY4UNKErZbjGturLr.sCaioLWp5ovSza2qssk5YSoeCRW	f	20	16	29.327052704664027	4.267061411633806	36
16	G1grosQ007	Xavier	$2b$12$QsrrEGN12LJFnvKQQyQChuuzjZNMcJHlBujhJwBRToXSBzZyMSvrm	f	6	18	12.381501948283853	4.799892480522492	24
17	Gelz_25	Gelo	$2b$12$t.l.OUVUMd8b6kC.gbyzHODSc9Fmu5QAZuTbwTcsBAImu7dH3cBpy	f	2	3	21.372010462921207	6.9684299565906445	5
\.


--
-- Name: game_game_id_seq; Type: SEQUENCE SET; Schema: public; Owner: dimitri
--

SELECT pg_catalog.setval('public.game_game_id_seq', 86, true);


--
-- Name: game_participant_stats_participant_stats_id_seq; Type: SEQUENCE SET; Schema: public; Owner: dimitri
--

SELECT pg_catalog.setval('public.game_participant_stats_participant_stats_id_seq', 10, true);


--
-- Name: match_match_id_seq; Type: SEQUENCE SET; Schema: public; Owner: dimitri
--

SELECT pg_catalog.setval('public.match_match_id_seq', 46, true);


--
-- Name: team_match_team_id_seq; Type: SEQUENCE SET; Schema: public; Owner: dimitri
--

SELECT pg_catalog.setval('public.team_match_team_id_seq', 92, true);


--
-- Name: team_player_match_participant_id_seq; Type: SEQUENCE SET; Schema: public; Owner: dimitri
--

SELECT pg_catalog.setval('public.team_player_match_participant_id_seq', 421, true);


--
-- Name: user_user_id_seq; Type: SEQUENCE SET; Schema: public; Owner: dimitri
--

SELECT pg_catalog.setval('public.user_user_id_seq', 35, true);


--
-- Name: alembic_version alembic_version_pkc; Type: CONSTRAINT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.alembic_version
    ADD CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num);


--
-- Name: game_participant_stats game_participant_stats_pkey; Type: CONSTRAINT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.game_participant_stats
    ADD CONSTRAINT game_participant_stats_pkey PRIMARY KEY (participant_stats_id);


--
-- Name: game game_pkey; Type: CONSTRAINT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.game
    ADD CONSTRAINT game_pkey PRIMARY KEY (game_id);


--
-- Name: match match_pkey; Type: CONSTRAINT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.match
    ADD CONSTRAINT match_pkey PRIMARY KEY (match_id);


--
-- Name: team team_pkey; Type: CONSTRAINT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.team
    ADD CONSTRAINT team_pkey PRIMARY KEY (match_team_id);


--
-- Name: team_player team_player_pkey; Type: CONSTRAINT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.team_player
    ADD CONSTRAINT team_player_pkey PRIMARY KEY (match_participant_id);


--
-- Name: user user_pkey; Type: CONSTRAINT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public."user"
    ADD CONSTRAINT user_pkey PRIMARY KEY (user_id);


--
-- Name: user user_real_name_key; Type: CONSTRAINT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public."user"
    ADD CONSTRAINT user_real_name_key UNIQUE (real_name);


--
-- Name: user user_username_key; Type: CONSTRAINT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public."user"
    ADD CONSTRAINT user_username_key UNIQUE (username);


--
-- Name: game game_away_team_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.game
    ADD CONSTRAINT game_away_team_id_fkey FOREIGN KEY (away_team_id) REFERENCES public.team(match_team_id);


--
-- Name: game game_home_team_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.game
    ADD CONSTRAINT game_home_team_id_fkey FOREIGN KEY (home_team_id) REFERENCES public.team(match_team_id);


--
-- Name: game game_match_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.game
    ADD CONSTRAINT game_match_id_fkey FOREIGN KEY (match_id) REFERENCES public.match(match_id);


--
-- Name: game_participant_stats game_participant_stats_game_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.game_participant_stats
    ADD CONSTRAINT game_participant_stats_game_id_fkey FOREIGN KEY (game_id) REFERENCES public.game(game_id);


--
-- Name: game_participant_stats game_participant_stats_match_participant_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.game_participant_stats
    ADD CONSTRAINT game_participant_stats_match_participant_id_fkey FOREIGN KEY (match_participant_id) REFERENCES public.team_player(match_participant_id);


--
-- Name: game game_winner_team_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.game
    ADD CONSTRAINT game_winner_team_id_fkey FOREIGN KEY (winner_team_id) REFERENCES public.team(match_team_id);


--
-- Name: match match_creator_fkey; Type: FK CONSTRAINT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.match
    ADD CONSTRAINT match_creator_fkey FOREIGN KEY (creator) REFERENCES public."user"(user_id);


--
-- Name: team team_match_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.team
    ADD CONSTRAINT team_match_id_fkey FOREIGN KEY (match_id) REFERENCES public.match(match_id);


--
-- Name: team_player team_player_match_team_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.team_player
    ADD CONSTRAINT team_player_match_team_id_fkey FOREIGN KEY (match_team_id) REFERENCES public.team(match_team_id);


--
-- Name: team_player team_player_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: dimitri
--

ALTER TABLE ONLY public.team_player
    ADD CONSTRAINT team_player_user_id_fkey FOREIGN KEY (user_id) REFERENCES public."user"(user_id);


--
-- PostgreSQL database dump complete
--

\unrestrict H78RgaQXDRoMVhjkqbyzbA5fkJC3YxOUr2yb25HktLJvHwUBfmytdK57sLzrMEH

