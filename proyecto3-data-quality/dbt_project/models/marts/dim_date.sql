-- dim_date generada con date_spine de dbt-utils, cubriendo el rango real
-- de fechas observado en rental y payment (no un rango hardcodeado).
--
-- Nota: para evitar la dependencia del paquete dbt-utils en un proyecto
-- de portafolio (que añade complejidad de instalación), se genera el
-- spine con un recursive CTE nativo de DuckDB.

with recursive bounds as (
    select
        min(rental_date)::date as min_date,
        max(rental_date)::date as max_date
    from {{ ref('stg_rental') }}
),

date_spine as (
    select min_date as day from bounds
    union all
    select day + interval 1 day
    from date_spine, bounds
    where day + interval 1 day <= bounds.max_date
)

select
    day::date                          as date_day,
    extract(year from day)             as year,
    extract(month from day)            as month,
    extract(day from day)              as day_of_month,
    extract(dow from day)              as day_of_week,
    strftime(day, '%A')                 as day_name,
    strftime(day, '%B')                 as month_name,
    extract(quarter from day)          as quarter,
    case when extract(dow from day) in (0, 6) then true else false end as is_weekend

from date_spine
