--
-- PostgreSQL database dump
--

\restrict gmJE6RcLQkk1jUYt9K4nD8AbfEf6ZJg0TSJmgVwO5UKMCTzqdO1h5w4qWKD6yEx

-- Dumped from database version 18.7
-- Dumped by pg_dump version 18.7

-- Started on 2026-12-01 12:58:05

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- TOC entry 224 (class 1259 OID 16420)
-- Name: air_quality; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.air_quality (
    air_quality_id integer NOT NULL,
    location_id integer DEFAULT 1 NOT NULL,
    pm10 numeric(8,2),
    pm2_5 numeric(8,2),
    observed_at timestamp without time zone NOT NULL
);


ALTER TABLE public.air_quality OWNER TO postgres;

--
-- TOC entry 223 (class 1259 OID 16419)
-- Name: air_quality_air_quality_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.air_quality_air_quality_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.air_quality_air_quality_id_seq OWNER TO postgres;

--
-- TOC entry 5068 (class 0 OID 0)
-- Dependencies: 223
-- Name: air_quality_air_quality_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.air_quality_air_quality_id_seq OWNED BY public.air_quality.air_quality_id;


--
-- TOC entry 226 (class 1259 OID 16437)
-- Name: flood; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.flood (
    flood_id integer NOT NULL,
    location_id integer DEFAULT 1 NOT NULL,
    river_discharge numeric(10,4),
    observed_date date NOT NULL
);


ALTER TABLE public.flood OWNER TO postgres;

--
-- TOC entry 225 (class 1259 OID 16436)
-- Name: flood_flood_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.flood_flood_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.flood_flood_id_seq OWNER TO postgres;

--
-- TOC entry 5069 (class 0 OID 0)
-- Dependencies: 225
-- Name: flood_flood_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.flood_flood_id_seq OWNED BY public.flood.flood_id;


--
-- TOC entry 220 (class 1259 OID 16391)
-- Name: locations; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.locations (
    location_id integer NOT NULL,
    location_name character varying(150) NOT NULL,
    latitude numeric(10,7) NOT NULL,
    longitude numeric(10,7) NOT NULL
);


ALTER TABLE public.locations OWNER TO postgres;

--
-- TOC entry 219 (class 1259 OID 16390)
-- Name: locations_location_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.locations_location_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.locations_location_id_seq OWNER TO postgres;

--
-- TOC entry 5070 (class 0 OID 0)
-- Dependencies: 219
-- Name: locations_location_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.locations_location_id_seq OWNED BY public.locations.location_id;


--
-- TOC entry 228 (class 1259 OID 16454)
-- Name: solar; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.solar (
    solar_id integer NOT NULL,
    location_id integer DEFAULT 1 NOT NULL,
    observed_at timestamp with time zone NOT NULL,
    solar_radiation numeric(10,2)
);


ALTER TABLE public.solar OWNER TO postgres;

--
-- TOC entry 227 (class 1259 OID 16453)
-- Name: solar_solar_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.solar_solar_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.solar_solar_id_seq OWNER TO postgres;

--
-- TOC entry 5071 (class 0 OID 0)
-- Dependencies: 227
-- Name: solar_solar_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.solar_solar_id_seq OWNED BY public.solar.solar_id;


--
-- TOC entry 222 (class 1259 OID 16403)
-- Name: weather; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.weather (
    weather_id integer NOT NULL,
    location_id integer NOT NULL,
    temperature_2m numeric(5,2),
    rain numeric(8,2),
    precipitation numeric(8,2),
    wind_speed_10m numeric(8,2),
    visibility numeric(10,2),
    observed_at timestamp without time zone NOT NULL
);


ALTER TABLE public.weather OWNER TO postgres;

--
-- TOC entry 221 (class 1259 OID 16402)
-- Name: weather_weather_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.weather_weather_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE public.weather_weather_id_seq OWNER TO postgres;

--
-- TOC entry 5072 (class 0 OID 0)
-- Dependencies: 221
-- Name: weather_weather_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.weather_weather_id_seq OWNED BY public.weather.weather_id;


--
-- TOC entry 4878 (class 2604 OID 16423)
-- Name: air_quality air_quality_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.air_quality ALTER COLUMN air_quality_id SET DEFAULT nextval('public.air_quality_air_quality_id_seq'::regclass);


--
-- TOC entry 4880 (class 2604 OID 16440)
-- Name: flood flood_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.flood ALTER COLUMN flood_id SET DEFAULT nextval('public.flood_flood_id_seq'::regclass);


--
-- TOC entry 4876 (class 2604 OID 16394)
-- Name: locations location_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.locations ALTER COLUMN location_id SET DEFAULT nextval('public.locations_location_id_seq'::regclass);


--
-- TOC entry 4882 (class 2604 OID 16457)
-- Name: solar solar_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.solar ALTER COLUMN solar_id SET DEFAULT nextval('public.solar_solar_id_seq'::regclass);


--
-- TOC entry 4877 (class 2604 OID 16406)
-- Name: weather weather_id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.weather ALTER COLUMN weather_id SET DEFAULT nextval('public.weather_weather_id_seq'::regclass);


--
-- TOC entry 5058 (class 0 OID 16420)
-- Dependencies: 224
-- Data for Name: air_quality; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.air_quality (air_quality_id, location_id, pm10, pm2_5, observed_at) FROM stdin;
2	1	79.20	42.40	2026-11-27 00:00:00
3	1	81.50	42.10	2026-11-27 01:00:00
4	1	82.90	41.60	2026-11-27 02:00:00
5	1	83.40	41.10	2026-11-27 03:00:00
6	1	80.10	39.50	2026-11-27 04:00:00
7	1	72.90	37.40	2026-11-27 05:00:00
8	1	67.80	35.20	2026-11-27 06:00:00
9	1	66.80	34.30	2026-11-27 07:00:00
10	1	61.20	33.10	2026-11-27 08:00:00
11	1	113.90	40.90	2026-11-27 09:00:00
12	1	130.40	46.60	2026-11-27 10:00:00
13	1	126.70	45.80	2026-11-27 11:00:00
14	1	126.70	44.60	2026-11-27 12:00:00
15	1	125.30	42.00	2026-11-27 13:00:00
16	1	90.30	34.20	2026-11-27 14:00:00
17	1	125.70	43.80	2026-11-27 15:00:00
18	1	120.10	43.30	2026-11-27 16:00:00
19	1	111.50	42.00	2026-11-27 17:00:00
20	1	97.80	40.90	2026-11-27 18:00:00
21	1	82.70	39.80	2026-11-27 19:00:00
22	1	72.20	39.10	2026-11-27 20:00:00
23	1	70.50	40.00	2026-11-27 21:00:00
24	1	73.80	41.40	2026-11-27 22:00:00
25	1	76.10	42.60	2026-11-27 23:00:00
26	1	75.70	43.00	2026-11-28 00:00:00
27	1	74.00	42.50	2026-11-28 01:00:00
28	1	72.60	41.70	2026-11-28 02:00:00
29	1	74.00	41.10	2026-11-28 03:00:00
30	1	71.00	39.70	2026-11-28 04:00:00
31	1	68.00	38.30	2026-11-28 05:00:00
32	1	72.60	38.20	2026-11-28 06:00:00
33	1	85.00	41.20	2026-11-28 07:00:00
34	1	84.80	43.70	2026-11-28 08:00:00
35	1	137.40	53.00	2026-11-28 09:00:00
36	1	126.20	50.40	2026-11-28 10:00:00
37	1	100.40	41.60	2026-11-28 11:00:00
38	1	98.00	38.50	2026-11-28 12:00:00
39	1	98.70	36.30	2026-11-28 13:00:00
40	1	74.30	30.20	2026-11-28 14:00:00
41	1	104.80	36.40	2026-11-28 15:00:00
42	1	104.50	36.60	2026-11-28 16:00:00
43	1	112.70	38.30	2026-11-28 17:00:00
44	1	115.30	40.30	2026-11-28 18:00:00
45	1	94.50	39.50	2026-11-28 19:00:00
46	1	73.80	37.30	2026-11-28 20:00:00
47	1	63.10	36.60	2026-11-28 21:00:00
48	1	57.60	35.30	2026-11-28 22:00:00
49	1	53.70	34.30	2026-11-28 23:00:00
50	1	51.80	33.80	2026-11-29 00:00:00
51	1	49.40	33.20	2026-11-29 01:00:00
52	1	46.10	32.10	2026-11-29 02:00:00
53	1	43.10	30.60	2026-11-29 03:00:00
54	1	40.70	28.90	2026-11-29 04:00:00
55	1	41.20	27.40	2026-11-29 05:00:00
56	1	43.20	26.80	2026-11-29 06:00:00
57	1	45.80	27.90	2026-11-29 07:00:00
58	1	44.10	30.00	2026-11-29 08:00:00
59	1	51.00	29.60	2026-11-29 09:00:00
60	1	45.10	26.50	2026-11-29 10:00:00
61	1	43.50	24.60	2026-11-29 11:00:00
62	1	57.50	25.30	2026-11-29 12:00:00
63	1	79.90	26.50	2026-11-29 13:00:00
64	1	102.20	27.60	2026-11-29 14:00:00
65	1	112.70	28.20	2026-11-29 15:00:00
66	1	109.70	27.40	2026-11-29 16:00:00
67	1	113.20	28.00	2026-11-29 17:00:00
68	1	119.20	29.70	2026-11-29 18:00:00
69	1	115.70	30.30	2026-11-29 19:00:00
70	1	94.80	28.30	2026-11-29 20:00:00
71	1	65.40	24.90	2026-11-29 21:00:00
72	1	52.20	23.60	2026-11-29 22:00:00
73	1	50.30	24.30	2026-11-29 23:00:00
74	1	50.10	25.40	2026-11-30 00:00:00
75	1	46.10	25.60	2026-11-30 01:00:00
76	1	40.70	24.60	2026-11-30 02:00:00
77	1	36.60	23.40	2026-11-30 03:00:00
78	1	32.40	21.80	2026-11-30 04:00:00
79	1	30.00	20.40	2026-11-30 05:00:00
80	1	30.00	19.50	2026-11-30 06:00:00
81	1	32.40	19.80	2026-11-30 07:00:00
82	1	31.90	20.30	2026-11-30 08:00:00
83	1	35.60	18.20	2026-11-30 09:00:00
84	1	45.30	17.00	2026-11-30 10:00:00
85	1	74.00	19.00	2026-11-30 11:00:00
86	1	101.50	21.80	2026-11-30 12:00:00
87	1	127.60	25.10	2026-11-30 13:00:00
88	1	152.30	28.60	2026-11-30 14:00:00
89	1	176.00	32.40	2026-11-30 15:00:00
90	1	195.60	35.50	2026-11-30 16:00:00
91	1	213.30	38.50	2026-11-30 17:00:00
92	1	250.50	45.30	2026-11-30 18:00:00
93	1	249.60	46.80	2026-11-30 19:00:00
94	1	214.70	43.30	2026-11-30 20:00:00
95	1	178.30	38.50	2026-11-30 21:00:00
96	1	129.00	32.60	2026-11-30 22:00:00
97	1	88.00	27.50	2026-11-30 23:00:00
\.


--
-- TOC entry 5060 (class 0 OID 16437)
-- Dependencies: 226
-- Data for Name: flood; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.flood (flood_id, location_id, river_discharge, observed_date) FROM stdin;
1	1	0.0500	2026-11-25
2	1	0.0400	2026-11-26
3	1	0.0400	2026-11-27
4	1	0.0300	2026-11-28
5	1	0.0300	2026-11-29
6	1	0.0300	2026-11-30
\.


--
-- TOC entry 5054 (class 0 OID 16391)
-- Dependencies: 220
-- Data for Name: locations; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.locations (location_id, location_name, latitude, longitude) FROM stdin;
1	UQU Al-Abdiyah Campus	21.3316027	39.9502219
\.


--
-- TOC entry 5062 (class 0 OID 16454)
-- Dependencies: 228
-- Data for Name: solar; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.solar (solar_id, location_id, observed_at, solar_radiation) FROM stdin;
1	1	2026-11-18 03:00:00+03	\N
2	1	2026-11-18 04:00:00+03	\N
3	1	2026-11-18 05:00:00+03	\N
4	1	2026-11-18 06:00:00+03	\N
5	1	2026-11-18 07:00:00+03	\N
6	1	2026-11-18 08:00:00+03	\N
7	1	2026-11-18 09:00:00+03	\N
8	1	2026-11-18 10:00:00+03	\N
9	1	2026-11-18 11:00:00+03	\N
10	1	2026-11-18 12:00:00+03	\N
11	1	2026-11-18 13:00:00+03	\N
12	1	2026-11-18 14:00:00+03	\N
13	1	2026-11-18 15:00:00+03	\N
14	1	2026-11-18 16:00:00+03	\N
15	1	2026-11-18 17:00:00+03	\N
16	1	2026-11-18 18:00:00+03	\N
17	1	2026-11-18 19:00:00+03	\N
18	1	2026-11-18 20:00:00+03	\N
19	1	2026-11-18 21:00:00+03	\N
20	1	2026-11-18 22:00:00+03	\N
21	1	2026-11-18 23:00:00+03	\N
22	1	2026-11-19 00:00:00+03	\N
23	1	2026-11-19 01:00:00+03	\N
24	1	2026-11-19 02:00:00+03	\N
25	1	2026-11-19 03:00:00+03	\N
26	1	2026-11-19 04:00:00+03	\N
27	1	2026-11-19 05:00:00+03	\N
28	1	2026-11-19 06:00:00+03	\N
29	1	2026-11-19 07:00:00+03	\N
30	1	2026-11-19 08:00:00+03	\N
31	1	2026-11-19 09:00:00+03	\N
32	1	2026-11-19 10:00:00+03	\N
33	1	2026-11-19 11:00:00+03	\N
34	1	2026-11-19 12:00:00+03	\N
35	1	2026-11-19 13:00:00+03	\N
36	1	2026-11-19 14:00:00+03	\N
37	1	2026-11-19 15:00:00+03	\N
38	1	2026-11-19 16:00:00+03	\N
39	1	2026-11-19 17:00:00+03	\N
40	1	2026-11-19 18:00:00+03	\N
41	1	2026-11-19 19:00:00+03	\N
42	1	2026-11-19 20:00:00+03	\N
43	1	2026-11-19 21:00:00+03	\N
44	1	2026-11-19 22:00:00+03	\N
45	1	2026-11-19 23:00:00+03	\N
46	1	2026-11-20 00:00:00+03	\N
47	1	2026-11-20 01:00:00+03	\N
48	1	2026-11-20 02:00:00+03	\N
49	1	2026-11-20 03:00:00+03	\N
50	1	2026-11-20 04:00:00+03	\N
51	1	2026-11-20 05:00:00+03	\N
52	1	2026-11-20 06:00:00+03	\N
53	1	2026-11-20 07:00:00+03	\N
54	1	2026-11-20 08:00:00+03	\N
55	1	2026-11-20 09:00:00+03	\N
56	1	2026-11-20 10:00:00+03	\N
57	1	2026-11-20 11:00:00+03	\N
58	1	2026-11-20 12:00:00+03	\N
59	1	2026-11-20 13:00:00+03	\N
60	1	2026-11-20 14:00:00+03	\N
61	1	2026-11-20 15:00:00+03	\N
62	1	2026-11-20 16:00:00+03	\N
63	1	2026-11-20 17:00:00+03	\N
64	1	2026-11-20 18:00:00+03	\N
65	1	2026-11-20 19:00:00+03	\N
66	1	2026-11-20 20:00:00+03	\N
67	1	2026-11-20 21:00:00+03	\N
68	1	2026-11-20 22:00:00+03	\N
69	1	2026-11-20 23:00:00+03	\N
70	1	2026-11-21 00:00:00+03	\N
71	1	2026-11-21 01:00:00+03	\N
72	1	2026-11-21 02:00:00+03	\N
73	1	2026-11-21 03:00:00+03	\N
74	1	2026-11-21 04:00:00+03	\N
75	1	2026-11-21 05:00:00+03	\N
76	1	2026-11-21 06:00:00+03	\N
77	1	2026-11-21 07:00:00+03	\N
78	1	2026-11-21 08:00:00+03	\N
79	1	2026-11-21 09:00:00+03	\N
80	1	2026-11-21 10:00:00+03	\N
81	1	2026-11-21 11:00:00+03	\N
82	1	2026-11-21 12:00:00+03	\N
83	1	2026-11-21 13:00:00+03	\N
84	1	2026-11-21 14:00:00+03	\N
85	1	2026-11-21 15:00:00+03	\N
86	1	2026-11-21 16:00:00+03	\N
87	1	2026-11-21 17:00:00+03	\N
88	1	2026-11-21 18:00:00+03	\N
89	1	2026-11-21 19:00:00+03	\N
90	1	2026-11-21 20:00:00+03	\N
91	1	2026-11-21 21:00:00+03	\N
92	1	2026-11-21 22:00:00+03	\N
93	1	2026-11-21 23:00:00+03	\N
94	1	2026-11-22 00:00:00+03	\N
95	1	2026-11-22 01:00:00+03	\N
96	1	2026-11-22 02:00:00+03	\N
\.


--
-- TOC entry 5056 (class 0 OID 16403)
-- Dependencies: 222
-- Data for Name: weather; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.weather (weather_id, location_id, temperature_2m, rain, precipitation, wind_speed_10m, visibility, observed_at) FROM stdin;
1	1	25.60	0.00	0.00	0.30	20240.00	2026-11-27 00:00:00
2	1	24.90	0.00	0.00	0.80	20240.00	2026-11-27 01:00:00
3	1	24.30	0.00	0.00	1.10	20240.00	2026-11-27 02:00:00
4	1	24.40	0.00	0.00	4.30	20220.00	2026-11-27 03:00:00
5	1	23.40	0.00	0.00	3.40	18960.00	2026-11-27 04:00:00
6	1	22.80	0.00	0.00	2.70	18960.00	2026-11-27 05:00:00
7	1	22.40	0.00	0.00	4.00	18960.00	2026-11-27 06:00:00
8	1	22.20	0.00	0.00	4.80	20220.00	2026-11-27 07:00:00
9	1	24.60	0.00	0.00	5.40	21240.00	2026-11-27 08:00:00
10	1	27.70	0.00	0.00	1.50	22280.00	2026-11-27 09:00:00
11	1	29.70	0.00	0.00	6.10	22280.00	2026-11-27 10:00:00
12	1	31.10	0.00	0.00	9.30	22280.00	2026-11-27 11:00:00
13	1	32.10	0.00	0.00	11.10	22260.00	2026-11-27 12:00:00
14	1	32.60	0.00	0.00	13.40	24040.00	2026-11-27 13:00:00
15	1	32.90	0.00	0.00	16.00	24040.00	2026-11-27 14:00:00
16	1	32.90	0.00	0.00	17.70	11520.00	2026-11-27 15:00:00
17	1	32.00	0.00	0.00	15.90	24020.00	2026-11-27 16:00:00
18	1	31.00	0.00	0.10	15.60	22240.00	2026-11-27 17:00:00
19	1	29.00	0.00	0.00	15.70	21220.00	2026-11-27 18:00:00
20	1	27.90	0.00	0.00	12.30	21200.00	2026-11-27 19:00:00
21	1	27.20	0.00	0.00	8.90	20180.00	2026-11-27 20:00:00
22	1	27.20	0.00	0.00	4.70	20180.00	2026-11-27 21:00:00
23	1	26.50	0.00	0.00	3.60	20160.00	2026-11-27 22:00:00
24	1	26.00	0.00	0.00	2.60	20160.00	2026-11-27 23:00:00
25	1	25.50	0.00	0.00	2.50	18920.00	2026-11-28 00:00:00
26	1	25.10	0.00	0.00	3.40	18900.00	2026-11-28 01:00:00
27	1	24.80	0.00	0.00	0.70	18900.00	2026-11-28 02:00:00
28	1	24.00	0.00	0.00	1.60	18900.00	2026-11-28 03:00:00
29	1	23.40	0.00	0.00	1.50	18900.00	2026-11-28 04:00:00
30	1	22.80	0.00	0.00	1.90	17200.00	2026-11-28 05:00:00
31	1	22.30	0.00	0.00	3.00	16060.00	2026-11-28 06:00:00
32	1	22.10	0.00	0.00	3.20	16040.00	2026-11-28 07:00:00
33	1	23.90	0.00	0.00	3.60	18900.00	2026-11-28 08:00:00
34	1	26.80	0.00	0.00	4.20	20140.00	2026-11-28 09:00:00
35	1	29.20	0.00	0.00	4.80	21160.00	2026-11-28 10:00:00
36	1	31.10	0.00	0.00	12.20	22160.00	2026-11-28 11:00:00
37	1	32.60	0.00	0.00	17.70	23920.00	2026-11-28 12:00:00
38	1	32.60	0.00	0.00	20.30	12200.00	2026-11-28 13:00:00
39	1	32.50	0.00	0.00	17.70	18960.00	2026-11-28 14:00:00
40	1	32.40	0.00	0.00	13.90	11860.00	2026-11-28 15:00:00
41	1	31.80	0.00	0.00	14.20	22340.00	2026-11-28 16:00:00
42	1	30.70	0.00	0.00	14.60	22140.00	2026-11-28 17:00:00
43	1	28.80	0.00	0.00	15.40	21120.00	2026-11-28 18:00:00
44	1	27.60	0.00	0.00	12.40	21120.00	2026-11-28 19:00:00
45	1	26.90	0.00	0.00	7.40	20100.00	2026-11-28 20:00:00
46	1	26.30	0.00	0.00	4.10	20100.00	2026-11-28 21:00:00
47	1	25.70	0.00	0.00	2.90	18860.00	2026-11-28 22:00:00
48	1	25.20	0.00	0.00	1.80	18860.00	2026-11-28 23:00:00
49	1	24.70	0.00	0.00	2.40	18840.00	2026-11-29 00:00:00
50	1	24.10	0.00	0.00	3.00	18840.00	2026-11-29 01:00:00
51	1	23.70	0.00	0.00	2.80	17160.00	2026-11-29 02:00:00
52	1	23.30	0.00	0.00	2.20	17160.00	2026-11-29 03:00:00
53	1	23.00	0.00	0.00	1.40	17160.00	2026-11-29 04:00:00
54	1	22.60	0.00	0.00	1.80	17160.00	2026-11-29 05:00:00
55	1	22.20	0.00	0.00	2.40	16020.00	2026-11-29 06:00:00
56	1	22.20	0.00	0.00	1.90	16020.00	2026-11-29 07:00:00
57	1	24.30	0.00	0.00	2.20	18820.00	2026-11-29 08:00:00
58	1	26.80	0.00	0.00	1.30	20060.00	2026-11-29 09:00:00
59	1	28.50	0.00	0.00	2.20	21060.00	2026-11-29 10:00:00
60	1	30.40	0.00	0.00	7.20	22060.00	2026-11-29 11:00:00
61	1	31.50	0.00	0.00	12.60	22060.00	2026-11-29 12:00:00
62	1	32.40	0.00	0.00	15.10	8600.00	2026-11-29 13:00:00
63	1	33.30	0.10	0.10	18.50	23780.00	2026-11-29 14:00:00
64	1	33.10	0.00	0.00	20.50	23760.00	2026-11-29 15:00:00
65	1	32.40	0.00	0.00	21.10	23760.00	2026-11-29 16:00:00
66	1	31.30	0.00	0.00	21.70	23760.00	2026-11-29 17:00:00
67	1	29.90	0.00	0.00	21.40	22040.00	2026-11-29 18:00:00
68	1	28.20	0.00	0.00	21.50	21020.00	2026-11-29 19:00:00
69	1	27.30	0.00	0.00	19.40	20020.00	2026-11-29 20:00:00
70	1	27.20	0.00	0.00	17.20	21020.00	2026-11-29 21:00:00
71	1	26.70	0.00	0.00	8.60	21020.00	2026-11-29 22:00:00
72	1	26.00	0.00	0.00	0.50	20020.00	2026-11-29 23:00:00
73	1	25.30	0.00	0.00	5.80	20000.00	2026-11-30 00:00:00
74	1	25.40	0.00	0.00	10.70	20000.00	2026-11-30 01:00:00
75	1	25.20	0.00	0.00	10.30	20000.00	2026-11-30 02:00:00
76	1	24.50	0.00	0.00	8.20	18780.00	2026-11-30 03:00:00
77	1	23.90	0.00	0.00	6.30	18780.00	2026-11-30 04:00:00
78	1	23.10	0.00	0.00	4.30	18780.00	2026-11-30 05:00:00
79	1	22.30	0.00	0.00	2.80	18780.00	2026-11-30 06:00:00
80	1	22.20	0.00	0.00	2.40	18760.00	2026-11-30 07:00:00
81	1	24.80	0.00	0.00	8.70	19980.00	2026-11-30 08:00:00
82	1	26.90	0.00	0.00	9.40	20980.00	2026-11-30 09:00:00
83	1	29.90	0.00	0.00	7.60	21960.00	2026-11-30 10:00:00
84	1	32.90	0.00	0.00	13.60	23660.00	2026-11-30 11:00:00
85	1	34.00	0.00	0.00	22.70	23660.00	2026-11-30 12:00:00
86	1	34.10	0.00	0.00	26.80	23660.00	2026-11-30 13:00:00
87	1	33.90	0.00	0.00	28.20	23640.00	2026-11-30 14:00:00
88	1	33.60	0.00	0.00	28.90	23640.00	2026-11-30 15:00:00
89	1	33.10	0.00	0.00	28.50	23640.00	2026-11-30 16:00:00
90	1	31.90	0.00	0.00	27.80	23640.00	2026-11-30 17:00:00
91	1	30.70	0.00	0.00	24.80	23620.00	2026-11-30 18:00:00
92	1	29.70	0.00	0.00	24.00	21920.00	2026-11-30 19:00:00
93	1	28.80	0.00	0.00	23.60	21920.00	2026-11-30 20:00:00
94	1	28.20	0.00	0.00	23.40	21920.00	2026-11-30 21:00:00
95	1	27.60	0.00	0.00	21.50	21920.00	2026-11-30 22:00:00
96	1	27.10	0.00	0.00	15.90	21920.00	2026-11-30 23:00:00
\.


--
-- TOC entry 5073 (class 0 OID 0)
-- Dependencies: 223
-- Name: air_quality_air_quality_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.air_quality_air_quality_id_seq', 97, true);


--
-- TOC entry 5074 (class 0 OID 0)
-- Dependencies: 225
-- Name: flood_flood_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.flood_flood_id_seq', 6, true);


--
-- TOC entry 5075 (class 0 OID 0)
-- Dependencies: 219
-- Name: locations_location_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.locations_location_id_seq', 1, true);


--
-- TOC entry 5076 (class 0 OID 0)
-- Dependencies: 227
-- Name: solar_solar_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.solar_solar_id_seq', 96, true);


--
-- TOC entry 5077 (class 0 OID 0)
-- Dependencies: 221
-- Name: weather_weather_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.weather_weather_id_seq', 96, true);


--
-- TOC entry 4891 (class 2606 OID 16428)
-- Name: air_quality air_quality_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.air_quality
    ADD CONSTRAINT air_quality_pkey PRIMARY KEY (air_quality_id);


--
-- TOC entry 4895 (class 2606 OID 16445)
-- Name: flood flood_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.flood
    ADD CONSTRAINT flood_pkey PRIMARY KEY (flood_id);


--
-- TOC entry 4885 (class 2606 OID 16400)
-- Name: locations locations_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.locations
    ADD CONSTRAINT locations_pkey PRIMARY KEY (location_id);


--
-- TOC entry 4899 (class 2606 OID 16462)
-- Name: solar solar_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.solar
    ADD CONSTRAINT solar_pkey PRIMARY KEY (solar_id);


--
-- TOC entry 4893 (class 2606 OID 16430)
-- Name: air_quality uq_air_quality_location_time; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.air_quality
    ADD CONSTRAINT uq_air_quality_location_time UNIQUE (location_id, observed_at);


--
-- TOC entry 4897 (class 2606 OID 16447)
-- Name: flood uq_flood_location_date; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.flood
    ADD CONSTRAINT uq_flood_location_date UNIQUE (location_id, observed_date);


--
-- TOC entry 4901 (class 2606 OID 16464)
-- Name: solar uq_solar_location_time; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.solar
    ADD CONSTRAINT uq_solar_location_time UNIQUE (location_id, observed_at);


--
-- TOC entry 4887 (class 2606 OID 16413)
-- Name: weather uq_weather_location_time; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.weather
    ADD CONSTRAINT uq_weather_location_time UNIQUE (location_id, observed_at);


--
-- TOC entry 4889 (class 2606 OID 16411)
-- Name: weather weather_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.weather
    ADD CONSTRAINT weather_pkey PRIMARY KEY (weather_id);


--
-- TOC entry 4903 (class 2606 OID 16431)
-- Name: air_quality fk_air_quality_location; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.air_quality
    ADD CONSTRAINT fk_air_quality_location FOREIGN KEY (location_id) REFERENCES public.locations(location_id);


--
-- TOC entry 4904 (class 2606 OID 16448)
-- Name: flood fk_flood_location; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.flood
    ADD CONSTRAINT fk_flood_location FOREIGN KEY (location_id) REFERENCES public.locations(location_id);


--
-- TOC entry 4905 (class 2606 OID 16465)
-- Name: solar fk_solar_location; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.solar
    ADD CONSTRAINT fk_solar_location FOREIGN KEY (location_id) REFERENCES public.locations(location_id);


--
-- TOC entry 4902 (class 2606 OID 16414)
-- Name: weather fk_weather_location; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.weather
    ADD CONSTRAINT fk_weather_location FOREIGN KEY (location_id) REFERENCES public.locations(location_id);


-- Completed on 2026-12-01 12:58:05

--
-- PostgreSQL database dump complete
--

\unrestrict gmJE6RcLQkk1jUYt9K4nD8AbfEf6ZJg0TSJmgVwO5UKMCTzqdO1h5w4qWKD6yEx

