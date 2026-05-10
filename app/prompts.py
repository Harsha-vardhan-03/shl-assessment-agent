def get_clarification(context, turn_count):
    missing = []
    if not context.get('role'):
        missing.append('role')
    if not context.get('level'):
        missing.append('level')
    if not context.get('skills') or len(context.get('skills', [])) < 1:
        missing.append('skills')
    
    if turn_count == 1 and len(missing) >= 2:
        return "I'd be happy to help you find the right SHL assessments! To give you the best recommendations, could you tell me:\n\n1. What role or position are you hiring for?\n2. What level is this position (entry, mid, senior, executive)?\n3. What key skills or competencies should the assessment measure?"
    
    if 'role' in missing or 'level' in missing:
        return "To narrow down the options, could you tell me the job role and seniority level you're hiring for?"
    
    if 'skills' in missing:
        return "What specific skills or competencies would you like to assess? For example, technical skills like Java or Python, or soft skills like leadership or communication?"
    
    return "Could you provide a bit more detail about what you're looking for?"


def get_refusal(topic="that topic"):
    return f"I'm designed to help with SHL assessment recommendations. I can't help with {topic}. If you'd like to find assessments for hiring or development, please let me know!"


def get_recommendation_reply(recommendations, context):
    if not recommendations:
        return "I couldn't find assessments matching your criteria. Could you adjust your requirements?"
    
    lines = ["Based on your requirements, here are the most relevant SHL assessments:\n"]
    
    for i, (assessment, score) in enumerate(recommendations, 1):
        lines.append(f"{i}. **{assessment.name}**")
        
        # FIXED: Handle both string and enum test_type properly
        try:
            test_type_str = assessment.test_type.value
        except AttributeError:
            test_type_str = str(assessment.test_type)
        lines.append(f"   Type: {test_type_str}")
        
        if assessment.description:
            desc = assessment.description[:150]
            if len(assessment.description) > 150:
                desc += "..."
            lines.append(f"   {desc}")
        if assessment.duration:
            lines.append(f"   Duration: ~{assessment.duration} minutes")
        lines.append("")
    
    lines.append("Would you like more details about any of these, or would you like to refine your search?")
    return '\n'.join(lines)