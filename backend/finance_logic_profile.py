
    def analyze_profile_impact(self, user_profile: Dict[str, Any], basic_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze how user profile affects financial recommendations"""
        is_married = user_profile.get('is_married', False)
        has_children = user_profile.get('has_children', False)
        num_children = user_profile.get('num_children', 0)
        age = user_profile.get('age', 30)
        
        monthly_average = basic_metrics.get('monthly_average', 0)
        
        impact_analysis = {
            'marital_status_impact': {},
            'children_impact': {},
            'age_impact': {},
            'recommendations': []
        }
        
        # Marital status impact
        if is_married:
            impact_analysis['marital_status_impact'] = {
                'status': 'متزوج',
                'impact': 'زيادة المصاريف الأساسية بنسبة 30-50%',
                'recommendations': [
                    'خطط ميزانية مشتركة مع الشريك',
                    'احتفظ بصندوق طوارئ أكبر (6 أشهر بدلاً من 3)',
                    'فكر في تأمين صحي عائلي'
                ]
            }
        else:
            impact_analysis['marital_status_impact'] = {
                'status': 'أعزب',
                'impact': 'مرونة أكبر في الادخار والاستثمار',
                'recommendations': [
                    'استغل فرصة الادخار العالية (يمكنك ادخار 30-40%)',
                    'ابدأ الاستثمار مبكراً',
                    'بناء أصول قبل الزواج'
                ]
            }
        
        # Children impact
        if has_children:
            monthly_child_cost = 1500 * num_children  # Estimated cost per child
            impact_analysis['children_impact'] = {
                'has_children': True,
                'num_children': num_children,
                'estimated_monthly_cost': monthly_child_cost,
                'impact': f'زيادة المصاريف بحوالي {monthly_child_cost} ريال شهرياً',
                'recommendations': [
                    f'خصص {monthly_child_cost * 0.2:.0f} ريال شهرياً لتعليم الأطفال',
                    'افتح حساب ادخار لكل طفل',
                    'فكر في تأمين تعليمي',
                    'خطط للمصاريف المستقبلية (جامعة، زواج)'
                ]
            }
        else:
            impact_analysis['children_impact'] = {
                'has_children': False,
                'impact': 'لا توجد مصاريف أطفال حالياً',
                'recommendations': [
                    'إذا كنت تخطط للإنجاب، ابدأ الادخار الآن',
                    'احسب تكلفة الطفل (1500-2000 ريال شهرياً)'
                ]
            }
        
        # Age impact
        if age < 30:
            impact_analysis['age_impact'] = {
                'age_group': 'شاب (أقل من 30)',
                'risk_tolerance': 'عالية',
                'recommendations': [
                    'استثمر بشكل أكثر جرأة (أسهم، صناديق نمو)',
                    'لديك وقت طويل للتعافي من الخسائر',
                    'ركز على بناء الثروة طويلة الأجل'
                ]
            }
        elif age < 45:
            impact_analysis['age_impact'] = {
                'age_group': 'متوسط العمر (30-45)',
                'risk_tolerance': 'متوسطة',
                'recommendations': [
                    'وازن بين الاستثمار والادخار',
                    'ابدأ التخطيط للتقاعد',
                    'نوع محفظتك الاستثمارية'
                ]
            }
        else:
            impact_analysis['age_impact'] = {
                'age_group': 'قرب التقاعد (45+)',
                'risk_tolerance': 'منخفضة',
                'recommendations': [
                    'ركز على الاستثمارات الآمنة',
                    'زد نسبة السيولة في محفظتك',
                    'خطط للتقاعد بجدية'
                ]
            }
        
        # Overall recommendations based on profile
        overall_recommendations = []
        
        if is_married and has_children:
            overall_recommendations.append(
                f'كعائلة من {num_children + 2} أفراد، يجب أن تكون ميزانيتك محافظة ومخططة بعناية'
            )
        elif is_married:
            overall_recommendations.append(
                'كزوجين بدون أطفال، لديكم فرصة ممتازة للادخار والاستثمار قبل الإنجاب'
            )
        else:
            overall_recommendations.append(
                'كشخص أعزب، استغل هذه الفترة لبناء أساس مالي قوي'
            )
        
        # Savings rate recommendation based on profile
        if has_children:
            recommended_savings_rate = 15
        elif is_married:
            recommended_savings_rate = 25
        else:
            recommended_savings_rate = 35
        
        current_savings_rate = (monthly_average * 0.2 / max(1, monthly_average)) * 100
        
        if current_savings_rate < recommended_savings_rate:
            overall_recommendations.append(
                f'حاول زيادة نسبة الادخار إلى {recommended_savings_rate}% (حالياً حوالي {current_savings_rate:.0f}%)'
            )
        
        impact_analysis['overall_recommendations'] = overall_recommendations
        impact_analysis['recommended_savings_rate'] = recommended_savings_rate
        
        return impact_analysis
