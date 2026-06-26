select
    f.film_id,
    f.title,
    f.release_year,
    f.rating,
    f.length_minutes,
    f.rental_rate,
    f.replacement_cost,
    f.rental_duration_days_allowed,
    fc.category_name

from {{ ref('stg_film') }} f
left join {{ ref('stg_film_category') }} fc
    on f.film_id = fc.film_id
