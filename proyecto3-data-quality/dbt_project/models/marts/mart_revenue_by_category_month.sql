-- Mart analítico: ingresos y volumen de rentas por categoría de película
-- y mes. Pensado para alimentar directamente un dashboard de BI.

select
    d.year,
    d.month,
    d.month_name,
    f.category_name,
    count(distinct fr.rental_id)   as total_rentals,
    sum(fr.amount_paid)             as total_revenue,
    round(avg(fr.amount_paid), 2)   as avg_revenue_per_rental,
    round(avg(fr.rental_duration_days), 1) as avg_rental_duration_days

from {{ ref('fct_rentals') }} fr
inner join {{ ref('dim_film') }} f
    on fr.film_id = f.film_id
inner join {{ ref('dim_date') }} d
    on fr.rental_date_day = d.date_day

group by 1, 2, 3, 4
order by 1, 2, total_revenue desc
